from app.ai.pipeline.flowmind_pipeline import (
    analyze_text
)
from app.ai.ocr.extract_text import extract_text_from_pdf_bytes

from app.models.activity_model import (
    ActivityLog
)

from app.models.user_model import Notification, UserProfile
from app.services.google_calendar_service import sync_calendar_event
from app.services.google_drive_service import upload_attachments_for_activity_log


PDF_OCR_MIMES = {"application/pdf"}
IMAGE_OCR_EXTS = {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp"}
PDF_OCR_MAX_BYTES = 15 * 1024 * 1024  # 15 MB — generous but keeps sync fast


def _attachment_is_pdf(filename: str, mime_type: str, file_bytes: bytes) -> bool:
    name = (filename or "").lower()
    mime = (mime_type or "").lower()
    if name.endswith(".pdf") or mime == "application/pdf":
        return True
    # PDF magic number: %PDF-
    if file_bytes and len(file_bytes) >= 5 and file_bytes[:5] == b"%PDF-":
        return True
    return False


def process_email(email_data, db, user_email=None):

    """
    email_data expected:
    {
        "sender": "",
        "subject": "",
        "body": "",
        "date": "",
        "has_attachment": False,
        "attachment_types": ""
    }
    """

    try:

        # =========================
        # CHECK IF EMAIL ALREADY EXISTS
        # =========================
        gmail_id = email_data.get("gmail_message_id")
        existing_email = db.query(ActivityLog).filter(
            ActivityLog.gmail_message_id == gmail_id
        ).first()
        
        if existing_email:
            # Email already exists, return it without creating duplicate
            return {
                "success": True,
                "email_id": existing_email.id,
                "ai_result": {
                    "ai_label": existing_email.ai_label,
                    "ai_score": existing_email.ai_score,
                    "ai_category": existing_email.ai_category,
                    "entities": existing_email.entities,
                    "normalized_deadline": existing_email.normalized_deadline,
                    "is_unwanted": existing_email.is_unwanted,
                    "is_important": existing_email.is_important,
                    "processing_status": existing_email.processing_status
                }
            }

        # =========================
        # PREPARE TEXT + ATTACHMENT OCR
        # =========================

        attachments_list = email_data.get("_attachments") or []
        ocr_extra_parts = []
        for idx, att in enumerate(attachments_list):
            fname = att.get("filename") or f"attachment_{idx}"
            mime = att.get("mime_type") or ""
            fbytes = att.get("bytes")
            if not fbytes:
                continue
            is_pdf = _attachment_is_pdf(fname, mime, fbytes)
            if not is_pdf:
                continue
            if len(fbytes) > PDF_OCR_MAX_BYTES:
                ocr_extra_parts.append(
                    f"\n[Attachment PDF OCR SKIPPED (too large): {fname} ({len(fbytes)} bytes)]\n"
                )
                continue
            try:
                print(f"[process_email] OCR attachment {idx}: {fname} ({len(fbytes)} bytes)")
                pdf_text = extract_text_from_pdf_bytes(fbytes) or ""
                if pdf_text.strip():
                    ocr_extra_parts.append(
                        f"\n\n=== BEGIN ATTACHMENT PDF OCR: {fname} ===\n"
                        f"{pdf_text[:6000]}\n"
                        f"=== END ATTACHMENT PDF OCR: {fname} ===\n"
                    )
            except Exception as ocr_exc:  # noqa: BLE001
                ocr_extra_parts.append(f"\n[Attachment PDF OCR failed for {fname}: {str(ocr_exc)[:200]}]\n")
                import traceback
                traceback.print_exc()

        body_text = email_data.get('body', '')
        subject_text = email_data.get('subject', '')

        full_text = f"""
        Subject: {subject_text}

        Body:
        {body_text}
        """

        if ocr_extra_parts:
            full_text = full_text.rstrip() + "\n\n" + "\n".join(ocr_extra_parts)

        # =========================
        # RUN AI PIPELINE
        # =========================

        ai_result = analyze_text(
            full_text, 
            sender=email_data.get("sender"), 
            subject=subject_text
        )

        # =========================
        # CREATE DB OBJECT
        # =========================

        email_log = ActivityLog(

        sender=email_data.get("sender"),

        subject=email_data.get("subject"),

        date=email_data.get("date"),

        summary=email_data.get("body"),

        drive_links=ai_result.get("links", []),

        has_attachment=email_data.get(
            "has_attachment",
            False
        ),

        attachment_types=email_data.get(
            "attachment_types"
        ),

        # AI FIELDS

        ai_label=ai_result.get(
            "ai_label"
        ),

        ai_score=ai_result.get(
            "ai_score"
        ),

        ai_category=ai_result.get(
            "ai_category"
        ),

        entities=ai_result.get(
            "entities"
        ),

        normalized_deadline=ai_result.get(
            "normalized_deadline"
        ),

        is_unwanted=ai_result.get(
            "is_unwanted"
        ),

        is_important=ai_result.get(
            "is_important"
        ),

        processing_status=ai_result.get(
            "processing_status"
        ),

        gmail_message_id=gmail_id,
        user_email=user_email,
    )

        # =========================
        # SAVE TO DB
        # =========================

        db.add(email_log)
        
        # Create notification ONLY if email is NOT unwanted AND has a normalized deadline AND no existing notification for this email
        if user_email and not ai_result.get("is_unwanted") and ai_result.get("normalized_deadline"):
            existing_notification = db.query(Notification).filter(
                Notification.gmail_message_id == gmail_id,
                Notification.user_email == user_email
            ).first()
            if not existing_notification:
                notification = Notification(
                    user_email=user_email,
                    gmail_message_id=gmail_id,
                    title=f"Upcoming {ai_result.get('ai_category', 'deadline')}",
                    message=f"From: {email_data.get('sender')}\nSubject: {email_data.get('subject')}",
                    type="urgent" if ai_result.get("ai_category") == "urgent_form" else "info",
                    deadline_date=ai_result.get("normalized_deadline")
                )
                db.add(notification)

        db.commit()

        db.refresh(email_log)

        # =========================
        # AUTO GOOGLE CALENDAR SYNC (CREATE or UPDATE)
        # Calls sync_calendar_event() which implements:
        #  - High-confidence gating (ai_score >= 0.75, LLM validated deadline,
        #    NER DEADLINE_RAW present, trusted classification)
        #  - Payload SHA-256 change detection → UPDATE existing Google event
        #    when email/deadline changes (never duplicate)
        #  - Double dedup: DB (user_email+gmail_message_id UniqueConstraint) +
        #    API-side events.list lookup via FlowMind extended property
        #  - Retention-safe: ActivityLog deletion NEVER deletes Google events
        #    (handled in database_cleanup_service.py via 'deleted_app_only' status)
        # Calendar errors are non-fatal (email still saved successfully).
        # =========================
        _calendar_error = None
        _calendar_status = None
        if (
            user_email
            and not ai_result.get("is_unwanted")
        ):
            try:
                user = db.query(UserProfile).filter(
                    UserProfile.user_email == user_email
                ).first()
                if user and user.refresh_token:
                    calendar_ok, _event_id, calendar_msg = sync_calendar_event(
                        db=db,
                        user=user,
                        activity_log=email_log,
                        email_body=email_data.get("body"),
                    )
                    _calendar_status = calendar_msg
                    if not calendar_ok and calendar_msg:
                        _calendar_error = calendar_msg
                        if "low confidence" in calendar_msg.lower() or "deadline in the past" in calendar_msg.lower() or "unparseable" in calendar_msg.lower() or "unwanted email" in calendar_msg.lower():
                            # Intentional skip, not a hard failure
                            print(f"[calendar] skip (intentional) log_id={email_log.id}: {calendar_msg}")
                        else:
                            print(f"[calendar] sync failed for log_id={email_log.id}: {calendar_msg}")
                    elif calendar_ok:
                        print(f"[calendar] sync {_calendar_status or 'ok'} for log_id={email_log.id} (event_id={_event_id})")
                else:
                    print(f"[calendar] no user/refresh_token for {user_email}, skipping calendar sync (log_id={email_log.id})")
            except Exception as cal_exc:  # noqa: BLE001
                _calendar_error = str(cal_exc)
                print(f"[calendar] unexpected error while syncing event for log_id={email_log.id}: {cal_exc}")
                import traceback
                traceback.print_exc()

        response = {
            "success": True,
            "email_id": email_log.id,
            "ai_result": ai_result,
        }
        if _calendar_status:
            response["calendar_status"] = _calendar_status
        if _calendar_error:
            response["calendar_error"] = _calendar_error

        # =========================
        # AUTO GOOGLE DRIVE UPLOAD (run AFTER Calendar to keep commits simple)
        # Iterates attachments in email_data['_attachments'] (if any).
        # - Organises into folder hierarchy per ai_category (creates if missing)
        # - Triple dedup: DB unique(user+msg+att) + DB content-sha256 + remote
        #   appProperties scan
        # - Original filename preserved, with ' (2)' suffix disambiguation only
        #   if Drive already contains an unrelated file with the same name.
        # Drive errors are non-fatal — email + calendar still saved.
        # =========================
        _drive_results = []
        attachments_list = email_data.get("_attachments") or []
        if attachments_list and user_email and not ai_result.get("is_unwanted"):
            try:
                user = db.query(UserProfile).filter(
                    UserProfile.user_email == user_email
                ).first()
                if user and user.refresh_token:
                    per_att = upload_attachments_for_activity_log(
                        db=db,
                        user=user,
                        activity_log_id=email_log.id,
                        gmail_message_id=gmail_id,
                        ai_category=ai_result.get("ai_category") or "unknown",
                        attachments=attachments_list,
                        entities=ai_result.get("entities"),
                        links=ai_result.get("links"),
                        subject=email_data.get("subject"),
                        sender=email_data.get("sender"),
                        email_body=email_data.get("body"),
                    )
                    _drive_results.extend(per_att)
                    # Also update activity_log.drive_links with newly-uploaded
                    # webViewLinks (so frontend can click through)
                    if per_att:
                        new_links = []
                        existing_links = email_log.drive_links or []
                        if isinstance(existing_links, list):
                            new_links.extend([str(x) for x in existing_links if isinstance(x, str)])
                        for r in per_att:
                            if r.get("ok") and r.get("web_view_link"):
                                link = r["web_view_link"]
                                if link not in new_links:
                                    new_links.append(link)
                        if new_links != list(existing_links or []):
                            email_log.drive_links = new_links
                            db.commit()
                            db.refresh(email_log)
                else:
                    print(f"[drive] no user/refresh_token for {user_email}, skipping attachment upload (log_id={email_log.id}, att={len(attachments_list)})")
            except Exception as dr_exc:  # noqa: BLE001
                print(f"[drive] unexpected error uploading attachments for log_id={email_log.id}: {dr_exc}")
                import traceback
                traceback.print_exc()
                response["drive_error"] = str(dr_exc)
        if _drive_results:
            response["drive_results"] = _drive_results

        return response

    except Exception as e:

        db.rollback()

        return {

            "success": False,

            "error": str(e)
        }
from app.ai.pipeline.flowmind_pipeline import (
    analyze_text
)

from app.models.activity_model import (
    ActivityLog
)

from app.models.user_model import Notification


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
        # PREPARE TEXT
        # =========================

        full_text = f"""
        Subject: {email_data.get('subject', '')}

        Body:
        {email_data.get('body', '')}
        """

        # =========================
        # RUN AI PIPELINE
        # =========================

        ai_result = analyze_text(
            full_text, 
            sender=email_data.get("sender"), 
            subject=email_data.get("subject")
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

        return {

            "success": True,

            "email_id": email_log.id,

            "ai_result": ai_result
        }

    except Exception as e:

        db.rollback()

        return {

            "success": False,

            "error": str(e)
        }
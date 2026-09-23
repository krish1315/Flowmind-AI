"""One-shot backfill: reprocess ActivityLogs that already have `normalized_deadline`
set but failed to create CalendarEvents due to the old strict calendar gate
(score 0.75 + unknown-category hard-block).

Also fixes any ActivityLog rows that still have ai_category='unknown' even
though they had deadline + entity signals (the old pipeline never promoted
them after LLM said IMPORTANT).

Run once after deploying the fix:
    python backfill_fix_deadlines.py

Safe to re-run (idempotent) — calendar dedup + activity_log reclassification
guard against duplicate side effects.
"""

import sys
import os

# Ensure project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timezone, timedelta

from app.database.database import SessionLocal
from app.models.activity_model import ActivityLog
from app.models.user_model import UserProfile
from app.models.calendar_event_model import CalendarEvent
from app.ai.pipeline.flowmind_pipeline import analyze_text
from app.services.google_calendar_service import (
    _is_high_confidence_event,
    sync_calendar_event,
)


def main():
    db = SessionLocal()
    try:
        past_cutoff = datetime.now(timezone.utc) - timedelta(days=14)
        logs = (
            db.query(ActivityLog)
            .filter(ActivityLog.normalized_deadline.isnot(None))
            .filter(ActivityLog.date >= past_cutoff.isoformat())
            .order_by(ActivityLog.created_at.desc())
            .all()
        )
        print(f"[backfill] Found {len(logs)} ActivityLog rows with normalized_deadline (last 14d).")

        fixed = 0
        calendar_pushes = 0
        calendar_skipped_intentional = 0
        calendar_failed = 0
        already_ok = 0

        for log in logs:
            changed = False

            # --- 1) Re-classify ai_category if still unknown/untrusted ---
            cat = (log.ai_category or "").lower()
            score = log.ai_score or 0.0
            should_rerun_pipeline = (
                cat == "unknown"
                or score < 0.60
                or not log.entities
                or not (log.entities or {}).get("ASSIGNMENT")
            )

            if should_rerun_pipeline and log.summary and log.user_email:
                full_text = (
                    f"Subject: {log.subject or ''}\n\n"
                    f"Body:\n{log.summary or ''}\n"
                )
                try:
                    new_ai = analyze_text(
                        full_text,
                        sender=log.sender or "Unknown",
                        subject=log.subject or "Unknown",
                    )
                except Exception as exc:  # noqa: BLE001
                    print(f"[backfill] Pipeline error on log_id={log.id}: {exc}")
                    new_ai = None

                if new_ai:
                    # Apply only the missing fields (don't overwrite links or
                    # is_unwanted if the original had something correct)
                    new_cat = (new_ai.get("ai_category") or "").lower()
                    if new_cat and new_cat != cat:
                        log.ai_category = new_cat
                        cat = new_cat
                        changed = True
                    new_label = new_ai.get("ai_label")
                    if new_label and new_label != (log.ai_label or ""):
                        log.ai_label = new_label
                        changed = True
                    new_score = new_ai.get("ai_score")
                    if new_score and abs((new_score or 0) - (log.ai_score or 0)) > 1e-6:
                        log.ai_score = new_score
                        score = new_score
                        changed = True
                    new_entities = new_ai.get("entities")
                    if new_entities and isinstance(new_entities, dict):
                        merged = {**(log.entities or {}), **new_entities}
                        if merged != (log.entities or {}):
                            log.entities = merged
                            changed = True
                    new_deadline = new_ai.get("normalized_deadline")
                    if new_deadline and not log.normalized_deadline:
                        log.normalized_deadline = new_deadline
                        changed = True
                    if new_ai.get("processing_status") == "success":
                        log.processing_status = "success"
                        changed = True

            # --- 2) Check calendar gate with the NEW relaxed function ---
            eligible_after_fix = _is_high_confidence_event(log)
            user = None
            if eligible_after_fix and log.user_email:
                user = (
                    db.query(UserProfile)
                    .filter(UserProfile.user_email == log.user_email)
                    .first()
                )

            pushed = False
            push_msg = ""
            if eligible_after_fix and user and user.refresh_token:
                existing_cal = (
                    db.query(CalendarEvent)
                    .filter(
                        CalendarEvent.user_email == log.user_email,
                        CalendarEvent.gmail_message_id == log.gmail_message_id,
                    )
                    .first()
                )
                need_push = True
                if existing_cal and existing_cal.google_calendar_event_id and existing_cal.status == "created":
                    need_push = False
                    already_ok += 1
                if need_push:
                    try:
                        ok, _eid, msg = sync_calendar_event(
                            db=db,
                            user=user,
                            activity_log=log,
                            email_body=log.summary,
                        )
                        if ok:
                            pushed = True
                            calendar_pushes += 1
                            push_msg = f"calendar OK (event_id={_eid})"
                        else:
                            calendar_failed += 1
                            push_msg = f"calendar push failed: {msg}"
                    except Exception as exc:  # noqa: BLE001
                        import traceback
                        traceback.print_exc()
                        calendar_failed += 1
                        push_msg = f"calendar push exception: {exc}"
            elif eligible_after_fix and (not user or not getattr(user, "refresh_token", None)):
                calendar_skipped_intentional += 1
                push_msg = f"no user/refresh_token for user_email={log.user_email}"
            else:
                calendar_skipped_intentional += 1
                reason = (
                    "still not eligible after fix"
                    if not eligible_after_fix
                    else "other"
                )
                push_msg = reason

            if changed or pushed:
                db.commit()
                db.refresh(log)
                fixed += changed
            else:
                pass

            print(
                f"  log_id={log.id} subject={repr(log.subject)[:60]} "
                f"cat={cat} score={score:.3f} deadline={log.normalized_deadline} "
                f"eligible_new={eligible_after_fix} {push_msg}"
            )

        print("=" * 60)
        print(f"[backfill] SUMMARY")
        print(f"  total scanned             : {len(logs)}")
        print(f"  reclassified (fixed)      : {fixed}")
        print(f"  calendar pushes OK        : {calendar_pushes}")
        print(f"  calendar pushes FAILED    : {calendar_failed}")
        print(f"  calendar skipped (still not eligible/no user) : {calendar_skipped_intentional}")
        print(f"  already had CalendarEvent : {already_ok}")

    finally:
        db.close()


if __name__ == "__main__":
    main()

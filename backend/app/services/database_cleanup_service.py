from datetime import datetime, timezone, timedelta
from app.database.database import SessionLocal
from app.models.activity_model import ActivityLog
from app.models.user_model import Notification
from app.models.calendar_event_model import CalendarEvent
from app.models.drive_upload_model import DriveUpload


def _mark_calendar_events_decoupled(db, gmail_message_id: str, user_email: str):
    """When an ActivityLog is deleted by the retention/cleanup policy, we MUST
    NOT delete the Google Calendar event per business rule:
        'If an email is deleted from the application database due to the
         retention policy, do not delete the Google Calendar event unless
         explicitly required by future business logic.'

    Instead, we sever the FK link (already ondelete=SET NULL) and mark the row
    as 'deleted_app_only' so a future operator can still look up by
    google_calendar_event_id for manual reconciliation if ever needed.
    """
    rows = db.query(CalendarEvent).filter(
        CalendarEvent.gmail_message_id == gmail_message_id,
        CalendarEvent.user_email == user_email,
    ).all()
    for r in rows:
        # activity_log_id will be auto-nulled by FK SET NULL on activity_log deletion.
        # Explicit marker:
        if r.status != "deleted_app_only":
            r.status = "deleted_app_only"


def _mark_drive_uploads_decoupled(db, gmail_message_id: str, user_email: str):
    """Same rule applied to Google Drive files:
    Never delete a Google Drive file just because we deleted the activity_log
    (for retention policy / expired deadlines). Keep the DriveUpload mapping
    around and mark it 'deleted_app_only' so the file remains reachable in
    Drive and the mapping survives for audits.
    """
    rows = db.query(DriveUpload).filter(
        DriveUpload.gmail_message_id == gmail_message_id,
        DriveUpload.user_email == user_email,
    ).all()
    for r in rows:
        if r.status not in {"deleted_app_only", "failed"}:
            r.status = "deleted_app_only"


def cleanup_database():
    """
    Cleanup old/unnecessary records from the database:
    1. Delete Unwanted/Unknown emails after 3 days
    2. Delete emails with passed deadlines
    3. Delete associated notifications
    4. MARK (do NOT delete) CalendarEvent rows so Google events remain intact.
    """
    print("=== Starting database cleanup ===")
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        deleted_count = 0
        decoupled_calendar_count = 0

        # -------------------------
        # 1. Delete Unwanted/Unknown emails after 3 days
        # -------------------------
        three_days_ago = now - timedelta(days=3)
        old_emails = db.query(ActivityLog).filter(
            ActivityLog.created_at <= three_days_ago,
            ActivityLog.ai_category.in_(["unwanted", "unknown"])
        ).all()

        for email in old_emails:
            # Sever calendar mapping link first (NEVER delete Google event)
            if email.gmail_message_id and email.user_email:
                _mark_calendar_events_decoupled(db, email.gmail_message_id, email.user_email)
                _mark_drive_uploads_decoupled(db, email.gmail_message_id, email.user_email)
                decoupled_calendar_count += 1

            # Delete associated notifications
            db.query(Notification).filter(
                Notification.gmail_message_id == email.gmail_message_id,
                Notification.user_email == email.user_email
            ).delete(synchronize_session=False)
            # Delete email
            db.delete(email)
            deleted_count += 1

        # -------------------------
        # 2. Delete emails with passed deadlines
        # -------------------------
        deadline_emails = db.query(ActivityLog).filter(
            ActivityLog.normalized_deadline.isnot(None)
        ).all()

        for email in deadline_emails:
            try:
                if isinstance(email.normalized_deadline, str):
                    deadline = datetime.fromisoformat(email.normalized_deadline)
                else:
                    deadline = email.normalized_deadline

                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)

                if deadline < now:
                    # Sever calendar mapping link first (NEVER delete Google event)
                    if email.gmail_message_id and email.user_email:
                        _mark_calendar_events_decoupled(db, email.gmail_message_id, email.user_email)
                        _mark_drive_uploads_decoupled(db, email.gmail_message_id, email.user_email)
                        decoupled_calendar_count += 1

                    # Delete associated notifications
                    db.query(Notification).filter(
                        Notification.gmail_message_id == email.gmail_message_id,
                        Notification.user_email == email.user_email
                    ).delete(synchronize_session=False)
                    # Delete email
                    db.delete(email)
                    deleted_count += 1

            except Exception as e:
                print(f"Error processing email {email.id} for deadline cleanup: {e}")

        db.commit()
        print(
            f"=== Cleanup complete: deleted {deleted_count} activity_log rows, "
            f"decoupled {decoupled_calendar_count} calendar_event rows (NOT deleted on Google) ==="
        )
        return deleted_count

    except Exception as e:
        db.rollback()
        print(f"Error during cleanup: {e}")
        import traceback
        traceback.print_exc()
        return 0
    finally:
        db.close()

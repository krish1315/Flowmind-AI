from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, HTTPException, Query

from app.database.database import SessionLocal
from app.models.user_model import UserProfile
from app.models.activity_model import ActivityLog
from app.models.calendar_event_model import CalendarEvent
from app.services.google_calendar_service import (
    backfill_calendar_events_all_users,
    backfill_calendar_events_for_user,
    sync_calendar_event,
)

router = APIRouter()


# =========================
# ADMIN / ON-DEMAND SYNC ENDPOINTS
# =========================

@router.post("/sync-all")
def trigger_backfill_all_users(retry_failed: bool = Query(True, description="Also retry previously-failed calendar events")):
    """Trigger the calendar backfill for all users on-demand (admin)."""
    try:
        totals = backfill_calendar_events_all_users(retry_failed=retry_failed)
        return {"success": True, "totals": totals, "triggered_at": datetime.now(timezone.utc).isoformat()}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Backfill failed: {exc}")


@router.post("/sync/{user_email}")
def trigger_backfill_for_user(user_email: str, retry_failed: bool = True):
    """Trigger calendar backfill for a specific user."""
    db = SessionLocal()
    try:
        user = db.query(UserProfile).filter(UserProfile.user_email == user_email).first()
        if not user:
            raise HTTPException(status_code=404, detail=f"User {user_email} not found")
        stats = backfill_calendar_events_for_user(user_email, retry_failed=retry_failed)
        return {"success": True, "user_email": user_email, "stats": stats}
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        db.close()


@router.post("/sync-activity/{activity_log_id}")
def trigger_sync_single_activity_log(activity_log_id: int, force: bool = False):
    """Re-sync a single activity_log row with Google Calendar.

    Useful when an email's deadline is manually corrected or re-classified.
    Automatically performs an UPDATE in place of CREATE if:
      * a CalendarEvent.google_calendar_event_id already exists, AND
      * the payload_hash has changed (new deadline/subject/entities).

    If force=True we bypass the cached-hash equality check (still uses the
    DB/API dedup guarantees so duplicates are still impossible).
    """
    db = SessionLocal()
    try:
        activity_log = db.query(ActivityLog).filter(ActivityLog.id == activity_log_id).first()
        if not activity_log:
            raise HTTPException(status_code=404, detail=f"ActivityLog {activity_log_id} not found")
        user_email = activity_log.user_email
        if not user_email:
            raise HTTPException(status_code=400, detail="ActivityLog missing user_email")
        user = db.query(UserProfile).filter(UserProfile.user_email == user_email).first()
        if not user or not user.refresh_token:
            raise HTTPException(status_code=400, detail=f"No refresh token for user {user_email}")

        if force:
            # Force re-evaluation: temporarily mark the payload_hash as dirty so
            # sync_calendar_event treats any current state as changed → UPDATE (or CREATE).
            cal_row = db.query(CalendarEvent).filter(
                CalendarEvent.user_email == user_email,
                CalendarEvent.gmail_message_id == activity_log.gmail_message_id,
            ).first()
            if cal_row:
                cal_row.payload_hash = "__forced__"
                db.flush()

        ok, google_event_id, msg = sync_calendar_event(db, user, activity_log)
        if not ok:
            return {"success": False, "activity_log_id": activity_log_id, "message": msg}
        return {
            "success": True,
            "activity_log_id": activity_log_id,
            "google_calendar_event_id": google_event_id,
            "calendar_status": msg,  # "created" / "updated" / "no_change"
        }
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        db.close()


# =========================
# STATUS / LIST ENDPOINTS
# =========================

@router.get("/events/{user_email}")
def list_calendar_events(
    user_email: str,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    status: str | None = None,
    upcoming_only: bool = True,
    include_decoupled: bool = False,
):
    """Return calendar events we've persisted for a given user.

    Mirrors what we have in the DB (not a live Google API query);
    useful for debugging + frontend visibility.
    include_decoupled=True shows rows whose linked ActivityLog was deleted by
    the retention policy (status='deleted_app_only').
    """
    db = SessionLocal()
    try:
        user = db.query(UserProfile).filter(UserProfile.user_email == user_email).first()
        if not user:
            raise HTTPException(status_code=404, detail=f"User {user_email} not found")

        q = db.query(CalendarEvent).filter(CalendarEvent.user_email == user_email)
        if not include_decoupled:
            # Hide rows that were severed from ActivityLogs by the cleanup policy.
            q = q.filter(CalendarEvent.status != "deleted_app_only")
        if status:
            q = q.filter(CalendarEvent.status == status)
        if upcoming_only:
            min_start = datetime.now(timezone.utc) - timedelta(hours=12)
            q = q.filter(CalendarEvent.event_start_utc >= min_start)
        q = q.order_by(CalendarEvent.event_start_utc.asc()).offset(offset).limit(limit)

        rows = q.all()
        return {
            "user_email": user_email,
            "count": len(rows),
            "events": [
                {
                    "id": r.id,
                    "google_calendar_event_id": r.google_calendar_event_id,
                    "summary": r.event_summary,
                    "start_utc": r.event_start_utc.isoformat() if r.event_start_utc else None,
                    "end_utc": r.event_end_utc.isoformat() if r.event_end_utc else None,
                    "ai_category": r.ai_category,
                    "source_sender": r.source_sender,
                    "source_subject": r.source_subject,
                    "reminder_added": r.reminder_added,
                    "status": r.status,
                    "calendar_eligible": r.calendar_eligible,
                    "ai_confidence_score": r.ai_confidence_score,
                    "ai_trusted_classification": r.ai_trusted_classification,
                    "deadline_llm_validated": r.deadline_llm_validated,
                    "payload_hash": r.payload_hash,
                    "retry_count": r.retry_count,
                    "last_error": r.last_error,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in rows
            ],
        }
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        db.close()


@router.get("/stats/{user_email}")
def calendar_event_stats(user_email: str):
    """Per-user aggregate stats about calendar events we created."""
    db = SessionLocal()
    try:
        user = db.query(UserProfile).filter(UserProfile.user_email == user_email).first()
        if not user:
            raise HTTPException(status_code=404, detail=f"User {user_email} not found")

        base = db.query(CalendarEvent).filter(CalendarEvent.user_email == user_email)
        total = base.count()
        created = base.filter(CalendarEvent.status.in_(["created", "synced", "updated"])).count()
        failed = base.filter(CalendarEvent.status == "failed").count()
        eligible = base.filter(CalendarEvent.calendar_eligible.is_(True)).count()
        decoupled = base.filter(CalendarEvent.status == "deleted_app_only").count()

        return {
            "user_email": user_email,
            "total": total,
            "eligible_for_calendar": eligible,
            "created_synced_or_updated": created,
            "failed": failed,
            "decoupled_app_only_deleted": decoupled,
            "pending": max(0, total - created - failed - decoupled),
        }
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        db.close()

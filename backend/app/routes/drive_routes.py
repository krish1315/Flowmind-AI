from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Query

from app.database.database import SessionLocal
from app.models.user_model import UserProfile
from app.models.drive_upload_model import DriveFolder, DriveUpload


router = APIRouter()


@router.get("/folders/{user_email}")
def list_drive_folders(user_email: str):
    """Return the cached Drive folder hierarchy we've created in this user's Drive."""
    db = SessionLocal()
    try:
        user = db.query(UserProfile).filter(UserProfile.user_email == user_email).first()
        if not user:
            raise HTTPException(status_code=404, detail=f"User {user_email} not found")
        rows = db.query(DriveFolder).filter(DriveFolder.user_email == user_email).all()
        return {
            "user_email": user_email,
            "folders": [
                {
                    "folder_key": r.folder_key,
                    "folder_name": r.folder_name,
                    "google_folder_id": r.google_folder_id,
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


@router.get("/uploads/{user_email}")
def list_drive_uploads(
    user_email: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    status: str | None = None,
    ai_category: str | None = None,
):
    """Return list of DriveUpload records for a user (observability + future frontend)."""
    db = SessionLocal()
    try:
        user = db.query(UserProfile).filter(UserProfile.user_email == user_email).first()
        if not user:
            raise HTTPException(status_code=404, detail=f"User {user_email} not found")
        q = db.query(DriveUpload).filter(DriveUpload.user_email == user_email)
        if status:
            q = q.filter(DriveUpload.status == status)
        if ai_category:
            q = q.filter(DriveUpload.ai_category == ai_category)
        rows = q.order_by(DriveUpload.created_at.desc()).offset(offset).limit(limit).all()
        return {
            "user_email": user_email,
            "count": len(rows),
            "uploads": [
                {
                    "id": r.id,
                    "gmail_message_id": r.gmail_message_id,
                    "activity_log_id": r.activity_log_id,
                    "ai_category": r.ai_category,
                    "gmail_attachment_id": r.gmail_attachment_id,
                    "original_filename": r.original_filename,
                    "mime_type": r.mime_type,
                    "size_bytes": r.size_bytes,
                    "file_sha256": r.file_sha256,
                    "google_drive_file_id": r.google_drive_file_id,
                    "google_drive_folder_id": r.google_drive_folder_id,
                    "web_view_link": r.web_view_link,
                    "web_content_link": r.web_content_link,
                    "status": r.status,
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
def drive_upload_stats(user_email: str):
    db = SessionLocal()
    try:
        user = db.query(UserProfile).filter(UserProfile.user_email == user_email).first()
        if not user:
            raise HTTPException(status_code=404, detail=f"User {user_email} not found")
        base = db.query(DriveUpload).filter(DriveUpload.user_email == user_email)
        total = base.count()
        uploaded = base.filter(DriveUpload.status.in_(["uploaded", "duplicate_skipped"])).count()
        failed = base.filter(DriveUpload.status == "failed").count()
        decoupled = base.filter(DriveUpload.status == "deleted_app_only").count()
        categories = [r.ai_category for r in base.with_entities(DriveUpload.ai_category).distinct().all()]
        return {
            "user_email": user_email,
            "total": total,
            "uploaded_or_duplicate_skipped": uploaded,
            "failed": failed,
            "decoupled_app_only_deleted": decoupled,
            "categories_seen": sorted({c for c in categories if c}),
        }
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        db.close()


# For manual backfill / retry of failed uploads without re-downloading the email:
# Users should trigger /gmail/emails again since bytes are not persisted.
# This endpoint reports status only.

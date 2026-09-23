from datetime import datetime, timezone
import base64
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from app.database.database import SessionLocal
from app.models.user_model import UserProfile
from app.models.activity_model import ActivityLog
from app.services.email_processor_service import process_email
from app.config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
from app.services.google_drive_service import upload_attachments_for_activity_log


def _extract_body(payload) -> str:
    body = ""
    if "parts" in payload:
        def _walk_parts(parts_list):
            nonlocal body
            for part in parts_list:
                if part.get("mimeType") == "text/plain" and not part.get("filename"):
                    data = part.get("body", {}).get("data")
                    if data:
                        try:
                            body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
                            return True
                        except Exception:  # noqa: BLE001
                            pass
                nested = part.get("parts")
                if nested:
                    if _walk_parts(nested):
                        return True
            return False
        _walk_parts(payload["parts"])
    if not body:
        data = payload.get("body", {}).get("data")
        if data:
            try:
                body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
            except Exception:  # noqa: BLE001
                body = ""
    return body


def _extract_attachments(gmail_service, user_id: str, payload: dict) -> list:
    """Return list of dicts: {id, filename, mime_type, bytes}.

    Flattens nested multipart parts (e.g. multipart/mixed nested inside
    multipart/alternative) so we do not miss attachments buried under RFC-2046
    nested parts.
    """
    attachments = []

    def _walk(parts_list: list, top_level_mixed: bool = False):
        for part in parts_list:
            filename = (part.get("filename") or "").strip()
            mime_type = part.get("mimeType")
            # Recurse into nested multipart containers first (they have no filename, have parts[])
            if not filename and part.get("parts"):
                _walk(part["parts"], top_level_mixed=(mime_type == "multipart/mixed") or top_level_mixed)
                continue
            if not filename:
                continue
            # Resolve attachment bytes
            body = part.get("body") or {}
            attachment_id = body.get("attachmentId")
            data = body.get("data")
            raw = None
            if attachment_id:
                try:
                    att_resp = gmail_service.users().messages().attachments().get(
                        userId=user_id,
                        messageId=payload.get("messageId") if "messageId" in payload else "",
                        id=attachment_id,
                    ).execute()
                    data = att_resp.get("data")
                except Exception as exc:  # noqa: BLE001
                    print(f"[sync] Failed to download attachment {filename} ({attachment_id}): {exc}")
                    continue
            if data:
                try:
                    raw = base64.urlsafe_b64decode(data)
                except Exception as exc:  # noqa: BLE001
                    print(f"[sync] Failed to decode base64 for {filename}: {exc}")
                    continue
            if raw is None:
                continue
            attachments.append({
                "id": attachment_id or f"inline_{filename}",
                "filename": filename,
                "mime_type": mime_type,
                "bytes": raw,
            })
    parts = payload.get("parts") or []
    if parts:
        _walk(parts, top_level_mixed=(payload.get("mimeType") == "multipart/mixed"))
    return attachments


def sync_user_emails(user_email):
    """Sync new emails for a single user"""
    db = SessionLocal()
    try:
        # Get user from DB
        user = db.query(UserProfile).filter(
            UserProfile.user_email == user_email
        ).first()
        
        if not user or not user.access_token:
            print(f"No user or access token for {user_email}")
            return

        # Create credentials
        credentials = Credentials(
            token=user.access_token,
            refresh_token=user.refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=GOOGLE_CLIENT_ID,
            client_secret=GOOGLE_CLIENT_SECRET,
            scopes=[
                "https://mail.google.com/",
                "https://www.googleapis.com/auth/drive.file",
                "https://www.googleapis.com/auth/calendar",
                "openid",
                "email",
                "profile"
            ]
        )

        # Build Gmail service
        service = build("gmail", "v1", credentials=credentials)

        # Prepare query: fetch emails after last_fetched_email_timestamp or login_timestamp (if first sync)
        cutoff_timestamp = user.last_fetched_email_timestamp or user.login_timestamp
        query = ""
        if cutoff_timestamp:
            # Convert datetime to Unix timestamp (seconds since epoch)
            timestamp = int(cutoff_timestamp.timestamp())
            query = f"after:{timestamp}"

        print(f"Syncing emails for {user_email} with query: {query}")

        # Fetch email list
        results = service.users().messages().list(
            userId="me",
            q=query,
            maxResults=50  # Limit to 50 per sync to avoid overwhelming
        ).execute()

        messages = results.get("messages", [])
        if not messages:
            print(f"No new emails for {user_email}")
            return

        processed_count = 0
        latest_email_timestamp = user.last_fetched_email_timestamp

        # Process each email
        for message in reversed(messages):  # Process oldest first
            msg = service.users().messages().get(
                userId="me",
                id=message["id"],
                format="full"
            ).execute()

            # Extract headers
            payload = msg.get("payload", {})
            # Inject message id so _extract_attachments can call attachments.get() without it
            if "messageId" not in payload:
                payload["messageId"] = msg["id"]
            headers = payload.get("headers", [])

            subject = ""
            sender = ""
            date = ""
            internal_date = int(msg.get("internalDate", 0)) // 1000  # Convert ms to s

            for header in headers:
                if header["name"] == "Subject":
                    subject = header["value"]
                elif header["name"] == "From":
                    sender = header["value"]
                elif header["name"] == "Date":
                    date = header["value"]

            # Track latest timestamp
            email_datetime = datetime.fromtimestamp(internal_date, tz=timezone.utc)
            if not latest_email_timestamp or email_datetime > latest_email_timestamp:
                latest_email_timestamp = email_datetime

            # Extract body (handles nested multipart parts)
            body = _extract_body(payload)

            # Extract attachments (bytes + metadata) – recursive walk of nested parts
            attachments = _extract_attachments(service, "me", payload)

            # Attachment metadata summary (for legacy storage on activity_log)
            has_attachment = bool(attachments)
            attachment_types_meta = [
                {"filename": a["filename"], "mime_type": a["mime_type"]}
                for a in attachments
            ]

            # Prepare email data
            email_data = {
                "gmail_message_id": msg["id"],
                "sender": sender,
                "subject": subject,
                "date": date,
                "body": body,
                "has_attachment": has_attachment,
                "attachment_types": str(attachment_types_meta),
                # NEW: pass raw attachment bytes list so process_email can do Drive uploads
                "_attachments": attachments,
            }

            # Process email (duplicate check is handled inside process_email)
            result = process_email(email_data, db, user_email)
            if result.get("success"):
                processed_count += 1

        # Update user's last_fetched_email_timestamp
        if latest_email_timestamp:
            user.last_fetched_email_timestamp = latest_email_timestamp

        # Also refresh access token if needed
        if credentials.valid and credentials.token != user.access_token:
            user.access_token = credentials.token

        db.commit()
        print(f"Synced {processed_count} emails for {user_email}")

    except Exception as e:
        db.rollback()
        print(f"Error syncing emails for {user_email}: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


def sync_all_users_emails():
    """Sync emails for all users in the database"""
    print("=== Starting email sync for all users ===")
    db = SessionLocal()
    try:
        users = db.query(UserProfile).filter(
            UserProfile.access_token.isnot(None)
        ).all()

        for user in users:
            sync_user_emails(user.user_email)

        print("=== Email sync complete ===")
    except Exception as e:
        print(f"Error in sync_all_users_emails: {e}")
    finally:
        db.close()

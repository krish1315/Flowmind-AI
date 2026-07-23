from fastapi import APIRouter

from google.oauth2.credentials import Credentials

from app.database.database import SessionLocal

from app.services.gmail_service import (
    get_gmail_service
)

from app.services.email_processor_service import (
    process_email
)

from app.models.activity_model import (
    ActivityLog
)
from app.models.user_model import (
    Notification
)

from sqlalchemy.orm import Session

import base64

from app.ai.llm_validator.llm_validator import (
    generate_email_summary,
    generate_inbox_summary
)


router = APIRouter()

@router.delete("/delete-email/{gmail_message_id}")
def delete_email(
    gmail_message_id: str,
    access_token: str
):
    # Handle demo mode
    if access_token == "demo-access-token":
        return {
            "success": True,
            "message": "Demo email deleted successfully"
        }

    try:

        # =========================
        # GOOGLE CREDENTIALS
        # =========================

        credentials = Credentials(
            token=access_token
        )

        # =========================
        # GMAIL SERVICE
        # =========================

        service = get_gmail_service(
            credentials
        )

        # =========================
        # MOVE EMAIL TO TRASH IN GMAIL
        # =========================

        service.users().messages().trash(
            userId="me",
            id=gmail_message_id
        ).execute()

        # =========================
        # DELETE FROM DATABASE
        # =========================

        db = SessionLocal()

        email = db.query(
            ActivityLog
        ).filter(
            ActivityLog.gmail_message_id
            == gmail_message_id
        ).first()

        # Delete notifications for this email
        db.query(Notification).filter(
            Notification.gmail_message_id == gmail_message_id
        ).delete(synchronize_session=False)

        if email:

            db.delete(email)

            db.commit()

        db.close()

        return {

            "success": True,

            "message":
            "Email moved to trash successfully"
        }

    except Exception as e:

        return {

            "success": False,

            "error": str(e)
        }

@router.delete("/delete-unwanted")
def delete_unwanted_emails(
    access_token: str
):
    # Handle demo mode
    if access_token == "demo-access-token":
        return {
            "success": True,
            "deleted_emails": 5,
            "message": "Demo unwanted emails deleted successfully"
        }

    try:

        # =========================
        # GOOGLE CREDENTIALS
        # =========================

        credentials = Credentials(
            token=access_token
        )

        # =========================
        # GMAIL SERVICE
        # =========================

        service = get_gmail_service(
            credentials
        )

        # =========================
        # DATABASE SESSION
        # =========================

        db = SessionLocal()

        # =========================
        # FIND UNWANTED EMAILS
        # =========================

        unwanted_emails = db.query(
            ActivityLog
        ).filter(
            ActivityLog.is_unwanted == True
        ).all()

        deleted_count = 0

        # =========================
        # MOVE EMAILS TO TRASH
        # =========================

        for email in unwanted_emails:

            try:

                # MOVE TO TRASH IN GMAIL

                service.users().messages().trash(
                    userId="me",
                    id=email.gmail_message_id
                ).execute()

                # Delete notifications for this email
                db.query(Notification).filter(
                    Notification.gmail_message_id == email.gmail_message_id
                ).delete(synchronize_session=False)

                # DELETE FROM DATABASE

                db.delete(email)

                deleted_count += 1

            except Exception as inner_error:

                print(
                    f"Failed to delete: {inner_error}"
                )

        # =========================
        # COMMIT DATABASE
        # =========================

        db.commit()

        db.close()

        return {

            "success": True,

            "deleted_emails": deleted_count,

            "message":
            "Unwanted emails moved to trash successfully"
        }

    except Exception as e:

        return {

            "success": False,

            "error": str(e)
        }
    

@router.get("/emails/category/{category}")
def get_emails_by_category(
    category: str,
    user_email: str = None
):
    # Demo mode: return demo emails
    if user_email == "demo@flowmind.ai":
        demo_emails = []
        categories = ["unknown", "unwanted", "assignment", "meeting", "finance", "urgent_form"]
        
        for i in range(5):
            demo_emails.append({
                "id": i + 1,
                "gmail_message_id": f"demo_msg_{i}",
                "sender": f"demo{i+1}@example.com",
                "subject": f"Demo {category.capitalize()} Email {i+1}",
                "date": "Mon, 03 Jun 2026 00:00:00 GMT",
                "body": f"This is a demo {category} email body for testing purposes.",
                "ai_label": category,
                "ai_score": 0.85 + (i * 0.02),
                "ai_category": category,
                "entities": {},
                "normalized_deadline": None,
                "is_unwanted": category == "unwanted",
                "is_important": category in ["urgent_form", "assignment"]
            })
        
        return {
            "success": True,
            "category": category,
            "total_emails": len(demo_emails),
            "emails": demo_emails
        }

    try:

        # =========================
        # DATABASE SESSION
        # =========================

        db = SessionLocal()

        # =========================
        # FETCH EMAILS
        # =========================

        emails = db.query(
            ActivityLog
        ).filter(
            ActivityLog.ai_category == category
        ).all()

        # =========================
        # FORMAT RESPONSE
        # =========================

        results = []

        for email in emails:

            results.append({

                "id": email.id,

                "gmail_message_id":
                email.gmail_message_id,

                "sender": email.sender,

                "subject": email.subject,

                "date": email.date,

                "body": email.summary,
                
                "drive_links": email.drive_links,

                "ai_label": email.ai_label,

                "ai_score": email.ai_score,

                "ai_category":
                email.ai_category,

                "entities": email.entities,

                "normalized_deadline":
                email.normalized_deadline,

                "is_unwanted":
                email.is_unwanted,

                "is_important":
                email.is_important
            })

        db.close()

        return {

            "success": True,

            "category": category,

            "total_emails": len(results),

            "emails": results
        }

    except Exception as e:

        return {

            "success": False,

            "error": str(e)
        }
    
    
@router.get("/emails/categories")
def get_categories():
    return {
        "success": True,
        "categories": [
            "unknown",
            "unwanted",
            "assignment",
            "meeting",
            "finance",
            "urgent_form",
            "social_logins"
        ]
    }


@router.get("/emails")
def fetch_emails(access_token: str, refresh_token: str = None, user_email: str = None):
    print(f"Fetching emails for: {user_email}")
    print(f"Access token is demo: {access_token == 'demo-access-token'}")

    # Handle demo mode
    if access_token == "demo-access-token":
        demo_processed = []
        categories = ["unknown", "unwanted", "assignment", "meeting", "finance", "urgent_form"]
        
        for i in range(10):
            cat = categories[i % len(categories)]
            demo_processed.append({
                "id": i + 1,
                "gmail_message_id": f"demo_{i}",
                "sender": f"sender{i+1}@demo.com",
                "subject": f"Demo Email Subject {i+1}",
                "date": "Mon, 03 Jun 2026 00:00:00 GMT",
                "body": "Demo email body content here...",
                "ai_label": cat,
                "ai_score": 0.85 + (i * 0.01),
                "ai_category": cat,
                "is_unwanted": cat == "unwanted",
                "is_important": cat in ["urgent_form", "assignment"]
            })
        
        return {
            "success": True,
            "total_emails": len(demo_processed),
            "processed_emails": demo_processed
        }

    # =========================
    # REAL GMAIL MODE
    # =========================

    # =========================
    # GOOGLE CREDENTIALS
    # =========================
    from app.config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
    credentials = Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        scopes=[
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/drive.file",
            "openid",
            "email",
            "profile"
        ]
    )

    # =========================
    # GMAIL SERVICE
    # =========================

    service = get_gmail_service(
        credentials
    )

    # =========================
    # DATABASE SESSION
    # =========================

    db = SessionLocal()

    try:

        # =========================
        # FETCH EMAIL LIST
        # =========================

        results = service.users().messages().list(
            userId="me",
            maxResults=10
        ).execute()

        messages = results.get(
            "messages",
            []
        )

        processed_emails = []

        # =========================
        # LOOP THROUGH EMAILS
        # =========================

        for message in messages:

            msg = service.users().messages().get(
                userId="me",
                id=message["id"]
            ).execute()

            payload = msg.get(
                "payload",
                {}
            )

            headers = payload.get(
                "headers",
                []
            )

            subject = ""
            sender = ""
            date = ""

            # =========================
            # EXTRACT HEADERS
            # =========================

            for header in headers:

                if header["name"] == "Subject":

                    subject = header["value"]

                elif header["name"] == "From":

                    sender = header["value"]

                elif header["name"] == "Date":

                    date = header["value"]

            # =========================
            # BODY EXTRACTION
            # =========================

            body = ""

            if "parts" in payload:

                for part in payload["parts"]:

                    if part.get(
                        "mimeType"
                    ) == "text/plain":

                        data = part["body"].get(
                            "data"
                        )

                        if data:

                            body = base64.urlsafe_b64decode(
                                data
                            ).decode(
                                "utf-8",
                                errors="ignore"
                            )

            else:

                data = payload.get(
                    "body",
                    {}
                ).get("data")

                if data:

                    body = base64.urlsafe_b64decode(
                        data
                    ).decode(
                        "utf-8",
                        errors="ignore"
                    )

            # =========================
            # ATTACHMENT DETECTION
            # =========================

            has_attachment = False

            attachment_types = []

            parts = payload.get(
                "parts",
                []
            )

            for part in parts:

                filename = part.get(
                    "filename"
                )

                mime_type = part.get(
                    "mimeType"
                )

                if filename:

                    has_attachment = True

                    attachment_types.append({
                        "filename": filename,
                        "mime_type": mime_type
                    })

            # =========================
            # EMAIL DATA OBJECT
            # =========================

            email_data = {

    "gmail_message_id": msg["id"],

    "sender": sender,

    "subject": subject,

    "date": date,

    "body": body,

    "has_attachment": has_attachment,

    "attachment_types": str(
        attachment_types
    )
}

            # =========================
            # PROCESS EMAIL
            # =========================

            result = process_email(
                email_data,
                db,
                user_email
            )

            processed_emails.append(
                result
            )

        # =========================
        # FINAL RESPONSE
        # =========================

        return {

            "success": True,

            "total_emails": len(
                processed_emails
            ),

            "processed_emails": processed_emails
        }

    except Exception as e:
        print(f"Error fetching real emails: {e}")
        import traceback
        traceback.print_exc()
        return {

            "success": False,

            "error": str(e)
        }

    finally:

        db.close()


@router.post("/clean-duplicates")
def clean_duplicate_emails():
    """Clean up duplicate emails in the database"""
    try:
        db = SessionLocal()
        
        # Get all unique gmail_message_ids
        unique_ids = []
        duplicates_to_delete = []
        
        emails = db.query(ActivityLog).all()
        for email in emails:
            if email.gmail_message_id in unique_ids:
                duplicates_to_delete.append(email.id)
            else:
                unique_ids.append(email.gmail_message_id)
        
        # Delete duplicates
        if duplicates_to_delete:
            deleted_count = db.query(ActivityLog).filter(
                ActivityLog.id.in_(duplicates_to_delete)
            ).delete(synchronize_session=False)
            db.commit()
            result = {
                "success": True,
                "deleted_duplicates": deleted_count
            }
        else:
            result = {
                "success": True,
                "deleted_duplicates": 0,
                "message": "No duplicates found"
            }
        
        db.close()
        return result
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@router.post("/clear-all-data")
def clear_all_database_data():
    """Clear all data from all tables"""
    try:
        db = SessionLocal()
        
        # Delete all data from all tables
        db.query(ActivityLog).delete(synchronize_session=False)
        from app.models.recommendation_model import Recommendation
        db.query(Recommendation).delete(synchronize_session=False)
        db.query(Notification).delete(synchronize_session=False)
        from app.models.user_model import UserProfile
        db.query(UserProfile).delete(synchronize_session=False)
        
        db.commit()
        
        result = {
            "success": True,
            "message": "All data cleared successfully"
        }
        
        db.close()
        return result
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@router.get("/summary/{message_id}")
def get_email_summary(message_id: str, access_token: str, refresh_token: str = None):
    try:
        credentials = Credentials(token=access_token)
        service = get_gmail_service(credentials)
        
        # Get email from Gmail
        msg = service.users().messages().get(userId="me", id=message_id, format="full").execute()
        payload = msg.get("payload", {})
        headers = payload.get("headers", [])
        
        subject = ""
        sender = ""
        
        for header in headers:
            if header["name"] == "Subject":
                subject = header["value"]
            elif header["name"] == "From":
                sender = header["value"]
        
        # Get body
        body = ""
        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("mimeType") == "text/plain":
                    data = part["body"].get("data")
                    if data:
                        body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
        else:
            data = payload.get("body", {}).get("data")
            if data:
                body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
        
        # Generate summary using LLM
        summary = generate_email_summary(sender, subject, body)
        
        return {
            "success": True,
            "summary": summary
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/inbox-summary")
def get_inbox_summary(access_token: str, refresh_token: str = None, user_email: str = None):
    try:
        db = SessionLocal()
        emails = db.query(ActivityLog).filter(
            ActivityLog.user_email == user_email
        ).all()
        
        # Format emails for summary
        formatted_emails = [
            {
                "subject": email.subject,
                "ai_category": email.ai_category
            }
            for email in emails
        ]
        
        summary = generate_inbox_summary(formatted_emails)
        
        return {
            "success": True,
            "summary": summary
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
    finally:
        db.close()
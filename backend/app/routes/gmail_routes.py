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

from sqlalchemy.orm import Session

import base64


router = APIRouter()

@router.delete("/delete-email/{gmail_message_id}")
def delete_email(
    gmail_message_id: str,
    access_token: str
):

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
        # DELETE EMAIL FROM GMAIL
        # =========================

        service.users().messages().delete(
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

        if email:

            db.delete(email)

            db.commit()

        db.close()

        return {

            "success": True,

            "message":
            "Email deleted successfully"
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
        # DELETE EMAILS
        # =========================

        for email in unwanted_emails:

            try:

                # DELETE FROM GMAIL

                service.users().messages().delete(
                    userId="me",
                    id=email.gmail_message_id
                ).execute()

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
            "Unwanted emails deleted successfully"
        }

    except Exception as e:

        return {

            "success": False,

            "error": str(e)
        }
    

@router.get("/emails/category/{category}")
def get_emails_by_category(
    category: str
):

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
            ActivityLog.ai_label == category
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

                "body": email.body,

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
    
    
@router.get("/emails")
def fetch_emails(access_token: str):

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
                db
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

        return {

            "success": False,

            "error": str(e)
        }

    finally:

        db.close()
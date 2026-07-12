from fastapi import APIRouter
from google.oauth2.credentials import Credentials

from app.database.database import SessionLocal
from app.models.activity_model import ActivityLog

from app.services.gmail_service import get_gmail_service

router = APIRouter()


@router.get("/emails")
def fetch_emails(access_token: str):

    credentials = Credentials(token=access_token)

    service = get_gmail_service(credentials)
    db = SessionLocal()

    results = service.users().messages().list(
        userId="me",
        maxResults=10
    ).execute()

    messages = results.get("messages", [])

    email_data = []

    for message in messages:

        msg = service.users().messages().get(
            userId="me",
            id=message["id"]
        ).execute()

        headers = msg["payload"].get("headers", [])

        subject = ""
        sender = ""
        date = ""

        for header in headers:

            if header["name"] == "Subject":
                subject = header["value"]

            elif header["name"] == "From":
                sender = header["value"]

            elif header["name"] == "Date":
                date = header["value"]

        # Attachment detection
        has_attachment = False
        attachment_types = []

        parts = msg["payload"].get("parts", [])

        for part in parts:

            filename = part.get("filename")
            mime_type = part.get("mimeType")

            if filename:

                has_attachment = True

                attachment_types.append({
                    "filename": filename,
                    "mime_type": mime_type
                })

        # Store email data
        email_data.append({
            "subject": subject,
            "sender": sender,
            "date": date,
            "has_attachment": has_attachment,
            "attachments": attachment_types
        })

        activity = ActivityLog(
            sender=sender,
            subject=subject,
            date=date,
           has_attachment=has_attachment,
           attachment_types=str(attachment_types)
           )
        db.add(activity)
        
    db.commit()
    db.close()
    return email_data


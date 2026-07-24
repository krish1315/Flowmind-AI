from fastapi import APIRouter
from google.oauth2.credentials import Credentials

from googleapiclient.http import MediaInMemoryUpload

from app.services.gmail_service import get_gmail_service
from app.services.drive_service import get_drive_service

from app.services.telegram_service import (
    send_telegram_message
)

from app.config import (
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET
)

from app.services.ai_classifier_service import (
    classify_document
)

from app.services.drive_folder_service import (
    get_or_create_folder
)

from app.services.pdf_reader_service import (
    extract_pdf_text
)

router = APIRouter()


@router.get("/save-pdf-to-drive")
def save_pdf_to_drive(
    access_token: str,
    refresh_token: str
):

    credentials = Credentials(
    token=access_token,
    refresh_token=refresh_token,
    token_uri="https://oauth2.googleapis.com/token",
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET
)
    gmail_service = get_gmail_service(credentials)

    drive_service = get_drive_service(credentials)

    results = gmail_service.users().messages().list(
        userId="me",
        maxResults=10
    ).execute()

    messages = results.get("messages", [])

    uploaded_files = []

    for message in messages:

        msg = gmail_service.users().messages().get(
            userId="me",
            id=message["id"]
        ).execute()

        parts = msg["payload"].get("parts", [])

        for part in parts:

            filename = part.get("filename")

            mime_type = part.get("mimeType")

            body = part.get("body", {})

            attachment_id = body.get("attachmentId")

            if filename and "pdf" in filename.lower():

                attachment = gmail_service.users().messages().attachments().get(
                    userId="me",
                    messageId=message["id"],
                    id=attachment_id
                ).execute()

                import base64

                file_data = base64.urlsafe_b64decode(
                    attachment["data"]
                )

                pdf_text = extract_pdf_text(file_data)

                media = MediaInMemoryUpload(
                    file_data,
                    mimetype=mime_type
                )

                category = classify_document(
                    subject=msg.get("snippet", ""),
                    filename=filename,
                    snippet=msg.get("snippet", "")
                    )
                
                parent_id = get_or_create_folder(
                    drive_service,
                    category
                    )

                file_metadata = {
                    "name": filename,
                    "parents": [parent_id]
                    }

                uploaded_file = drive_service.files().create(
                    body=file_metadata,
                    media_body=media,
                    fields="id,name"
                ).execute()

                uploaded_files.append(uploaded_file)
                send_telegram_message(
                     f"✅ {filename} uploaded to Google Drive successfully."
                     )
                
                deadline = extract_deadline(
                    subject=filename,
                    snippet=(
                        msg.get("snippet", "") +
                        "\n" +
                        pdf_text[:4000]
                        )
                    )

    return {
        "uploaded_files": uploaded_files
    }
from app.ai.pipeline.flowmind_pipeline import (
    analyze_text
)

from app.models.activity_model import (
    ActivityLog
)


def process_email(email_data, db):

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

        ai_result = analyze_text(full_text)

        # =========================
        # CREATE DB OBJECT
        # =========================

        email_log = ActivityLog(

            sender=email_data.get("sender"),

            subject=email_data.get("subject"),

            date=email_data.get("date"),

            body=email_data.get("body"),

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

            gmail_message_id=email_data.get(
                "gmail_message_id"
                ),
        )

        # =========================
        # SAVE TO DB
        # =========================

        db.add(email_log)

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
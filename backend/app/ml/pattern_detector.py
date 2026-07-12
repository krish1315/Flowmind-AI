from collections import Counter

from app.database.database import SessionLocal
from app.models.activity_model import ActivityLog
from app.models.recommendation_model import Recommendation


def detect_repetitive_workflows():

    db = SessionLocal()

    logs = db.query(ActivityLog).all()

    sender_counter = Counter()

    pdf_counter = Counter()

    for log in logs:

        sender_counter[log.sender] += 1

        if "pdf" in str(log.attachment_types).lower():

            pdf_counter[log.sender] += 1

    recommendations = []

    # REPETITIVE SENDER DETECTION
    for sender, count in sender_counter.items():

        if count >= 1:

            suggestion_text = (
                f"Emails from {sender} appear repeatedly."
            )

            recommendation = Recommendation(
                workflow_type="repetitive_sender",
                sender=sender,
                confidence_score=80,
                suggestion=suggestion_text
            )

            db.add(recommendation)

            recommendations.append({
                "type": "repetitive_sender",
                "sender": sender,
                "frequency": count,
                "recommendation": suggestion_text
            })

    # PDF WORKFLOW DETECTION
    for sender, count in pdf_counter.items():

        if count >= 1:

            suggestion_text = (
                f"PDF workflows from {sender} can be automated."
            )

            recommendation = Recommendation(
                workflow_type="pdf_workflow",
                sender=sender,
                confidence_score=90,
                suggestion=suggestion_text
            )

            db.add(recommendation)

            recommendations.append({
                "type": "pdf_workflow",
                "sender": sender,
                "frequency": count,
                "recommendation": suggestion_text
            })

    db.commit()

    db.close()

    return recommendations
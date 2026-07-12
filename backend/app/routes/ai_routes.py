from fastapi import APIRouter
from app.database.database import SessionLocal
from app.models.recommendation_model import Recommendation
from fastapi import HTTPException
from pydantic import BaseModel

from app.ml.pattern_detector import (
    detect_repetitive_workflows
)

# =========================
# FLOWMIND AI IMPORT
# =========================

from app.ai.pipeline.flowmind_pipeline import (
    analyze_text
)

router = APIRouter()


# =========================
# REQUEST MODEL
# =========================

class TextRequest(BaseModel):

    text: str


@router.get("/detect-workflows")
def detect_workflows():

    recommendations = detect_repetitive_workflows()

    return recommendations


@router.get("/recommendations")
def get_recommendations():

    db = SessionLocal()

    recommendations = db.query(Recommendation).all()

    data = []

    for rec in recommendations:

        data.append({
            "id": rec.id,
            "workflow_type": rec.workflow_type,
            "sender": rec.sender,
            "confidence_score": rec.confidence_score,
            "suggestion": rec.suggestion,
            "approved": rec.approved
        })

    db.close()

    return data


@router.get("/approve/{recommendation_id}")
def approve_recommendation(recommendation_id: int):

    db = SessionLocal()

    recommendation = db.query(
        Recommendation
    ).filter(
        Recommendation.id == recommendation_id
    ).first()

    if not recommendation:

        raise HTTPException(
            status_code=404,
            detail="Recommendation not found"
        )

    recommendation.approved = True

    db.commit()

    db.close()

    return {
        "message": "Automation approved successfully",
        "recommendation_id": recommendation_id
    }


# ======================================================
# FLOWMIND AI TEXT ANALYSIS ROUTE
# ======================================================

@router.post("/analyze-text")

def analyze_text_route(data: TextRequest):

    result = analyze_text(
        data.text
    )

    return result
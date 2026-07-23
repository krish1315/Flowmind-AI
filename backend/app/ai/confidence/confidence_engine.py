# =========================
# CONFIDENCE THRESHOLD
# =========================

CONFIDENCE_THRESHOLD = 0.60


# =========================
# VALIDATE PREDICTION
# =========================

def validate_prediction(result):

    label = result["label"]

    score = result["score"]

    if score < CONFIDENCE_THRESHOLD:

        return {
            "label": "unknown",
            "score": score,
            "trusted": False
        }

    return {
        "label": label,
        "score": score,
        "trusted": True
    }
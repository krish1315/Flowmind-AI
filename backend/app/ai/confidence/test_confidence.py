from app.ai.confidence.confidence_engine import (
    validate_prediction
)


# HIGH CONFIDENCE
result1 = {
    "label": "assignment",
    "score": 0.95
}


# LOW CONFIDENCE
result2 = {
    "label": "finance",
    "score": 0.42
}


print(validate_prediction(result1))

print(validate_prediction(result2))
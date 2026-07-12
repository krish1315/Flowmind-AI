import torch

from transformers import (
    DistilBertTokenizerFast,
    DistilBertForSequenceClassification
)

# LOAD MODEL
model_path = "saved_models/distilbert_classifier"

tokenizer = DistilBertTokenizerFast.from_pretrained(model_path)

model = DistilBertForSequenceClassification.from_pretrained(model_path)

model.eval()


# LABEL MAP
id2label = {
    0: "assignment",
    1: "excel",
    2: "finance",
    3: "invoice",
    4: "meeting",
    5: "notes",
    6: "ppt",
    7: "research",
    8: "unknown",
    9: "urgent_form"
}


# PREDICTION FUNCTION
def predict_email(text):

    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=256
    )

    with torch.no_grad():
        outputs = model(**inputs)

    probs = torch.softmax(outputs.logits, dim=1)

    confidence, pred_class = torch.max(probs, dim=1)

    return {
        "label": id2label[pred_class.item()],
        "confidence": round(confidence.item(), 4)
    }


# TEST
sample = """
AI Assignment Submission
Please submit before tomorrow night.
assignment_final.pdf
"""

print(predict_email(sample))
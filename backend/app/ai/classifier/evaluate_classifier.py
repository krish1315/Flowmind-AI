from transformers import pipeline

from sklearn.metrics import classification_report


classifier = pipeline(
    "text-classification",
    model="saved_models/distilbert_classifier"
)


test_samples = [
    (
        "Submit assignment before Friday",
        "assignment"
    ),

    (
        "Join Zoom meeting tomorrow",
        "meeting"
    ),

    (
        "Attached invoice for payment",
        "invoice"
    ),

    (
        "Research paper attached",
        "research"
    )
]


y_true = []
y_pred = []


for text, label in test_samples:

    prediction = classifier(text)[0]["label"]

    y_true.append(label)

    y_pred.append(prediction)


print(
    classification_report(
        y_true,
        y_pred
    )
)
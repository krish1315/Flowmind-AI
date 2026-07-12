import spacy

from spacy.scorer import Scorer
from spacy.training import Example


# =========================
# LOAD MODEL
# =========================

nlp = spacy.load(
    "saved_models/flowmind_ner"
)


# =========================
# TEST DATA
# =========================

TEST_DATA = [

    (
        "Submit AI assignment before Friday 11 PM",
        {
            "entities": [
                (7, 20, "TASK"),
                (28, 40, "DEADLINE")
            ]
        }
    ),

    (
        "Zoom meeting on Monday at 4:30 PM",
        {
            "entities": [
                (0, 4, "PLATFORM"),
                (16, 22, "EVENT_DATE"),
                (26, 33, "TIME")
            ]
        }
    ),

    (
        "URGENT form submission due tomorrow midnight",
        {
            "entities": [
                (0, 6, "PRIORITY"),
                (27, 45, "DEADLINE")
            ]
        }
    )
]


# =========================
# EVALUATE MODEL
# =========================

scorer = Scorer()


examples = []


for text, annotations in TEST_DATA:

    doc = nlp.make_doc(text)

    example = Example.from_dict(
        doc,
        annotations
    )

    pred_doc = nlp(text)

    example.predicted = pred_doc

    examples.append(example)


scores = scorer.score(examples)


# =========================
# PRINT RESULTS
# =========================

print("\nNER EVALUATION RESULTS\n")

print(f"Precision: {scores['ents_p']:.2f}")

print(f"Recall: {scores['ents_r']:.2f}")

print(f"F1 Score: {scores['ents_f']:.2f}")
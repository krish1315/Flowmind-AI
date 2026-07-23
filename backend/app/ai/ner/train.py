import spacy
import random

from pathlib import Path
from spacy.training import Example
from spacy.util import minibatch, compounding

from training_data import TRAIN_DATA

# =========================
# ENTITY LABELS
# =========================

ENTITY_TYPES = [
    "DEADLINE",
    "EVENT_DATE",
    "TIME",
    "TASK",
    "PRIORITY",
    "PLATFORM",
    "LINK_TYPE"
]

# =========================
# MODEL SAVE LOCATION
# =========================

MODEL_OUTPUT = "saved_models/flowmind_ner"

# =========================
# CREATE MODEL
# =========================

nlp = spacy.blank("en")

ner = nlp.add_pipe("ner")

for ent in ENTITY_TYPES:
    ner.add_label(ent)

# =========================
# TRAINING
# =========================

optimizer = nlp.begin_training()

N_ITER = 50

for i in range(N_ITER):

    random.shuffle(TRAIN_DATA)

    losses = {}

    batches = minibatch(
        TRAIN_DATA,
        size=compounding(4.0, 32.0, 1.001)
    )

    for batch in batches:

        examples = []

        for text, annotations in batch:

            doc = nlp.make_doc(text)

            example = Example.from_dict(
                doc,
                annotations
            )

            examples.append(example)

        nlp.update(
            examples,
            drop=0.2,
            losses=losses
        )

    print(f"Iteration {i+1}")
    print(losses)

# =========================
# SAVE MODEL
# =========================

Path(MODEL_OUTPUT).mkdir(
    parents=True,
    exist_ok=True
)

nlp.to_disk(MODEL_OUTPUT)

print("\nMODEL TRAINED & SAVED SUCCESSFULLY")
print(f"Saved to: {MODEL_OUTPUT}")
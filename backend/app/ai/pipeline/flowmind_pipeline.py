import spacy
from transformers import pipeline

from app.ai.ocr.extract_text import (
    extract_text_from_image,
    extract_text_from_pdf
)

from app.ai.confidence.confidence_engine import (
    validate_prediction
)

from app.ai.date_normalizer.normalize_dates import (
    normalize_date
)




# =========================
# LOAD NER MODEL
# =========================

ner_model = spacy.load(
    "app/saved_models/flowmind_ner"
)


# =========================
# LOAD CLASSIFIER
# =========================

classifier = pipeline(
    "text-classification",
    model="app/saved_models/distilbert_classifier"
)


# =========================
# ENTITY EXTRACTION
# =========================

def extract_entities(text):

    doc = ner_model(text)

    entities = {}

    for ent in doc.ents:

        if ent.label_ == "DEADLINE":
            entities["DEADLINE_RAW"] = ent.text
            entities["DEADLINE_NORMALIZED"] = normalize_date(
                ent.text
                )
        else:
            entities[ent.label_] = ent.text

    return entities


# =========================
# EMAIL CLASSIFICATION
# =========================

def classify_text(text):

    short_text = text[:1000]

    result = classifier(short_text)

    label = result[0]["label"]

    score = result[0]["score"]

    trusted = score >= 0.60

    return {

        "label": label,

        "score": score,

        "trusted": trusted
    }

# =========================
# MAIN FLOWMIND PIPELINE
# =========================

def analyze_text(text):

    # CLASSIFICATION
    classification = classify_text(text)

    classification = validate_prediction(
        classification
    )

    # ENTITIES
    entities = extract_entities(text)

    # FINAL VALUES
    label = classification["label"]

    score = classification["score"]

    trusted = classification["trusted"]

    # UNWANTED DETECTION
    unwanted_labels = [
        "promotion",
        "marketing",
        "newsletter",
        "spam"
    ]

    is_unwanted = label in unwanted_labels

    is_important = not is_unwanted

    # DEADLINE
    normalized_deadline = entities.get(
        "DEADLINE_NORMALIZED"
    )

    # CATEGORY
    if is_unwanted:
        ai_category = "unwanted"
    else:
        ai_category = "important"

    # FINAL RESPONSE
    return {

        "classification": classification,

        "entities": entities,

        "ai_label": label,

        "ai_score": score,

        "trusted": trusted,

        "ai_category": ai_category,

        "normalized_deadline": normalized_deadline,

        "is_unwanted": is_unwanted,

        "is_important": is_important,

        "processing_status": "success"
    }

# =========================
# IMAGE PIPELINE
# =========================

def analyze_image(image_path):

    extracted_text = extract_text_from_image(image_path)

    return analyze_text(extracted_text)


# =========================
# PDF PIPELINE
# =========================

def analyze_pdf(pdf_path):

    extracted_text = extract_text_from_pdf(pdf_path)

    return analyze_text(extracted_text)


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

from app.ai.links.extract_links import (
    extract_links
)

from app.ai.llm_validator import (
    validate_unknown_email, validate_deadline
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

def analyze_text(text, sender="Unknown", subject="Unknown"):
    print("\n" + "="*50)
    print("FLOW MIND PIPELINE START")
    print(f"Sender: {sender}")
    print(f"Subject: {subject}")
    print(f"Text length: {len(text)} chars")
    
    # KEYWORD PRE-CHECK FOR CATEGORIES
    social_platforms = ["instagram", "twitter", "facebook", "linkedin", "tiktok", "snapchat", "reddit", "discord"]
    login_alert_keywords = ["login", "sign in", "signed in", "new login", "account access", "security alert", "suspicious", "unusual login"]
    unwanted_keywords = [
        "follow", "follower", "following", 
        "promotion", "sale", "discount", "offer", "deal", "limited time",
        "newsletter", "subscribe", "unsubscribe",
        "otp", "one-time password", "verify", "verification",
        "spam", "junk", "phishing", "scam",
        "notifications", "you have a new notification"
    ]
    combined_text = f"{sender} {subject} {text}".lower()
    
    # Check for Social Logins first
    has_social_platform = any(platform in combined_text for platform in social_platforms)
    has_login_alert = any(keyword in combined_text for keyword in login_alert_keywords)
    is_social_login = has_social_platform and has_login_alert
    print(f"Social login check: platform={has_social_platform}, login_alert={has_login_alert}, is_social_login={is_social_login}")
    
    # Check for unwanted
    keyword_match_unwanted = any(keyword in combined_text for keyword in unwanted_keywords) and not is_social_login
    print(f"Unwanted keyword check: match={keyword_match_unwanted}")

    # CLASSIFICATION
    classification = classify_text(text)
    print(f"Initial classifier result: {classification}")

    classification = validate_prediction(
        classification
    )
    print(f"After validate_prediction: {classification}")

    # ENTITIES
    entities = extract_entities(text)
    print(f"Extracted entities: {entities}")
    
    # LINKS
    links = extract_links(text)

    # FINAL VALUES
    label = classification["label"]
    score = classification["score"]
    trusted = classification["trusted"]

    # CATEGORY & UNWANTED DETECTION
    unwanted_labels = ["promotion", "marketing", "newsletter", "spam"]
    is_unwanted = (label in unwanted_labels) or keyword_match_unwanted
    print(f"Unwanted labels: {unwanted_labels}")
    print(f"Is unwanted (initial + keyword): {is_unwanted}")

    # CATEGORY
    if is_social_login:
        ai_category = "social_logins"
    elif is_unwanted:
        ai_category = "unwanted"
    else:
        category_map = {
            "assignment": "assignment",
            "meeting": "meeting",
            "finance": "finance",
            "urgent": "urgent_form",
            "important": "important"
        }
        ai_category = category_map.get(label.lower(), "unknown")
    print(f"AI category: {ai_category}")

    # LLM RECHECK ONLY FOR UNKNOWN CATEGORY
    if ai_category == "unknown":
        print("Running LLM recheck for unknown category...")
        is_unwanted = validate_unknown_email(sender, subject, text)
        if is_unwanted:
            ai_category = "unwanted"
            label = "unwanted"
            print("LLM marked as UNWANTED")
        else:
            ai_category = "unknown"  # Keep as unknown if LLM says not unwanted
            print("LLM marked as NOT unwanted, keeping as UNKNOWN")
    print(f"Final is_unwanted: {is_unwanted}")

    is_important = not is_unwanted

    # DEADLINE VALIDATION ONLY IF DEADLINE EXISTS
    normalized_deadline = entities.get("DEADLINE_NORMALIZED")
    deadline_raw = entities.get("DEADLINE_RAW")
    
    if normalized_deadline and deadline_raw:
        print(f"Running LLM deadline validation for: {deadline_raw}")
        is_important_deadline = validate_deadline(sender, subject, text, deadline_raw)
        if not is_important_deadline:
            normalized_deadline = None  # Clear deadline if not important
            print("Deadline marked as NOT important, cleared")

    print("="*50 + "\n")

    # FINAL RESPONSE
    return {
        "classification": classification,
        "entities": entities,
        "links": links,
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


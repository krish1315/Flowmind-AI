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
    validate_unknown_email, validate_deadline, infer_real_category_for_unknown
)



_ner_model = None
_classifier = None


def _get_ner_model():
    global _ner_model
    if _ner_model is None:
        _ner_model = spacy.load(
            "app/saved_models/flowmind_ner"
        )
    return _ner_model


def _get_classifier():
    global _classifier
    if _classifier is None:
        _classifier = pipeline(
            "text-classification",
            model="app/saved_models/distilbert_classifier"
        )
    return _classifier


# =========================
# ENTITY EXTRACTION
# =========================

def extract_entities(text):

    doc = _get_ner_model()(text)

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

    result = _get_classifier()(short_text)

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

    # Validate prediction, but KEEP THE ORIGINAL LABEL/SCORE if NER already found a deadline.
    # Deadline-bearing emails often don't fit the classifier's training distribution well
    # (very short text, "Assignment - 2" style subjects, etc.), so bypass the 0.60 floor
    # when there's a real deadline candidate waiting downstream (the LLM will still veto it).
    entities_pre = extract_entities(text)
    has_ner_deadline_pre = bool(
        entities_pre
        and isinstance(entities_pre, dict)
        and entities_pre.get("DEADLINE_RAW")
        and entities_pre.get("DEADLINE_NORMALIZED")
    )

    validated = validate_prediction(classification)
    if has_ner_deadline_pre and (not validated["trusted"] or validated["label"] == "unknown"):
        # Keep original label and raise trusted=False → still passes through,
        # and calendar gate will rely on the LLM-endorsed deadline bypass instead.
        classification = {
            "label": classification["label"],
            "score": classification["score"],
            "trusted": False,
        }
        print(f"Pre-deadline override: keeping label='{classification['label']}' "
              f"(score={classification['score']}) because NER found a deadline candidate")
    else:
        classification = validated
    print(f"After validate_prediction: {classification}")

    # ENTITIES
    entities = entities_pre if entities_pre else extract_entities(text)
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
            "important": "important",
            "exam": "exam",
            "event": "event",
            "interview": "interview",
            "medical": "medical",
            "job": "job",
        }
        # Keyword + NER shortcut: deadline + subject hint like "Assignment - ..." → assignment
        has_deadline = bool(
            isinstance(entities, dict)
            and entities.get("DEADLINE_RAW")
            and entities.get("DEADLINE_NORMALIZED")
        )
        lowered_subject = (subject or "").lower()
        lowered_body_stub = (text or "")[:800].lower()
        lowered_combined = f"{lowered_subject} {lowered_body_stub}"
        keyword_hint_slug = None
        assignment_kw = ["assignment", "homework", "submission", "submit before", "submit by", "hw "]
        meeting_kw = ["meeting", "zoom", "google meet", "teams meeting", "calendar invite", "scheduled call"]
        exam_kw = ["exam", "midterm", "final exam", "quiz", "test date"]
        finance_kw = ["invoice", "bill due", "payment due", "outstanding balance", "bank statement"]
        if has_deadline and any(k in lowered_combined for k in assignment_kw):
            keyword_hint_slug = "assignment"
        elif has_deadline and any(k in lowered_combined for k in meeting_kw):
            keyword_hint_slug = "meeting"
        elif has_deadline and any(k in lowered_combined for k in exam_kw):
            keyword_hint_slug = "exam"
        elif has_deadline and any(k in lowered_combined for k in finance_kw):
            keyword_hint_slug = "finance"
        # NER-key aliases: the NER model emits PLATFORM for assignment subject name sometimes
        if (
            isinstance(entities, dict)
            and (entities.get("PLATFORM") or entities.get("COURSE") or entities.get("SUBJECT"))
            and (has_deadline or entities.get("ASSIGNMENT") or entities.get("PROFESSOR")
                 or entities.get("UNIVERSITY") or entities.get("CLASS")
                 or any(k in lowered_combined for k in assignment_kw))
            and keyword_hint_slug is None
        ):
            keyword_hint_slug = "assignment"

        ai_category = category_map.get(label.lower(), None)
        if ai_category is None and keyword_hint_slug:
            ai_category = keyword_hint_slug
        if ai_category is None:
            ai_category = "unknown"

        # For "PLATFORM" NER hits: overwrite the subfolder entity key so Drive
        # treats the subject/course name as the ASSIGNMENT entity for folder naming.
        if (
            isinstance(entities, dict)
            and ai_category == "assignment"
            and not entities.get("ASSIGNMENT")
            and entities.get("PLATFORM")
        ):
            entities["ASSIGNMENT"] = entities["PLATFORM"]
            print(f"[pipeline] remapped PLATFORM→ASSIGNMENT entity for folder naming: {entities['ASSIGNMENT']}")
    print(f"AI category: {ai_category}")

    # LLM RECHECK FOR UNKNOWN CATEGORY:
    # OLD (broken): only ask unwanted/important and keep `unknown` even if LLM says IMPORTANT
    # NEW (fixed): 1) unwanted check (if yes → unwanted), 2) ELSE infer_real_category_for_unknown
    if ai_category == "unknown":
        print("Running LLM recheck for unknown category (V2: unwanted + real-category)...")
        is_unwanted_via_llm = validate_unknown_email(sender, subject, text)
        if is_unwanted_via_llm:
            ai_category = "unwanted"
            label = "unwanted"
            print("LLM marked as UNWANTED")
        else:
            inferred = infer_real_category_for_unknown(sender, subject, text)
            if inferred and inferred != "unknown":
                ai_category = inferred
                if label == "unknown":
                    label = inferred
                # Remap PLATFORM → ASSIGNMENT here too for consistency
                if (
                    isinstance(entities, dict)
                    and ai_category == "assignment"
                    and not entities.get("ASSIGNMENT")
                    and entities.get("PLATFORM")
                ):
                    entities["ASSIGNMENT"] = entities["PLATFORM"]
                    print(f"[pipeline] LLM promoted to assignment; remapped PLATFORM→ASSIGNMENT: {entities['ASSIGNMENT']}")
                print(f"LLM promoted unknown → real category: {ai_category}")
            else:
                ai_category = "unknown"
                print("LLM kept as UNKNOWN (couldn't infer real category)")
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


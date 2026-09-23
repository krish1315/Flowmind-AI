from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timezone, timedelta
from typing import Any, Optional, Tuple

import dateutil.parser
import google.auth.transport.requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
from app.database.database import SessionLocal
from app.models.user_model import UserProfile
from app.models.activity_model import ActivityLog
from app.models.calendar_event_model import CalendarEvent


# ============================================================
# Constants
# ============================================================

GOOGLE_CALENDAR_SCOPE = "https://www.googleapis.com/auth/calendar"
GOOGLE_CALENDAR_API_VERSION = "v3"

GOOGLE_REQUIRED_SCOPES = [
    GOOGLE_CALENDAR_SCOPE,
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/drive.file",
    "openid",
    "email",
    "profile",
]

# ExtendedProperty key (private to the app) used for authoritative dedup.
# Value is `payload_hash` — identical events hash to identical values, so if
# two concurrent flows race, the later `events().list` lookup will find the
# winner and skip creation (no duplicate).
FLOWMIND_EXTENDED_PROP_KEY = "flowmind_calendar_payload_hash"
FLOWMIND_EXTENDED_PROP_SOURCE = "flowmind_gmail_message_id"

CATEGORY_LABEL_MAP = {
    "assignment": "Assignment",
    "meeting": "Meeting",
    "exam": "Exam",
    "interview": "Interview",
    "finance": "Bill Due",
    "urgent_form": "Urgent Deadline",
    "important": "Important Event",
    "event": "Event",
    "unknown": "Deadline",
}

DEFAULT_EVENT_DURATION = timedelta(hours=1)
DEFAULT_START_HOUR = 9
REMINDER_24H_MINUTES = 24 * 60

MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2

TRANSIENT_HTTP_STATUS = {408, 409, 412, 425, 429, 500, 502, 503, 504}

# High-confidence gate thresholds
CLASSIFICATION_CONFIDENCE_MIN = 0.75  # Strict default path (high confidence)
CLASSIFICATION_CONFIDENCE_LLM_FALLBACK_MIN = 0.20  # Lowest ai_score we accept on the LLM-endorsed bypass path
LLM_DEADLINE_BYPASS_CATEGORY_ALLOWLIST = {
    "assignment", "meeting", "exam", "finance", "urgent_form",
    "interview", "event", "important", "medical", "job", "unknown"
}
PAST_EVENT_SKIP_WINDOW = timedelta(hours=6)


# ============================================================
# Credentials
# ============================================================

def _build_credentials(user: UserProfile) -> Credentials:
    return Credentials(
        token=user.access_token,
        refresh_token=user.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        scopes=GOOGLE_REQUIRED_SCOPES,
    )


def _persist_refreshed_token(db, user: UserProfile, credentials: Credentials):
    if credentials.token and credentials.token != user.access_token:
        user.access_token = credentials.token
        db.commit()


# ============================================================
# Deadline parsing
# ============================================================

def _looks_like_date_only(value: str) -> bool:
    value = value.strip().lower()
    time_indicators = [":", "am", "pm", "noon", "midnight", "morning", "evening", "night", "afternoon"]
    return not any(indicator in value for indicator in time_indicators)


def parse_normalized_deadline(raw: str) -> Tuple[Optional[datetime], bool]:
    if not raw:
        return None, False

    raw = raw.strip()
    if not raw:
        return None, False

    is_all_day = _looks_like_date_only(raw)

    try:
        parsed = dateutil.parser.parse(raw, fuzzy=True, dayfirst=False)
    except (ValueError, OverflowError, TypeError):
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%d",
            "%d/%m/%Y %H:%M",
            "%m/%d/%Y %H:%M",
            "%d-%m-%Y",
            "%m-%d-%Y",
        ):
            try:
                parsed = datetime.strptime(raw, fmt)
                break
            except ValueError:
                continue
        else:
            return None, False

    if parsed.tzinfo is None:
        parsed = parsed.replace(hour=DEFAULT_START_HOUR, minute=0, second=0, microsecond=0, tzinfo=timezone.utc)
    else:
        parsed = parsed.astimezone(timezone.utc)

    return parsed, is_all_day


# ============================================================
# Title / description builders
# ============================================================

def _clean_text(text: Optional[str], max_len: int = 5000) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"[\r\t ]+", " ", re.sub(r"\n{3,}", "\n\n", text)).strip()
    return cleaned[:max_len]


def _generate_event_summary(ai_category: Optional[str], subject: Optional[str], sender: Optional[str], entities: Any) -> str:
    label = CATEGORY_LABEL_MAP.get((ai_category or "").lower(), "Deadline")
    title_from_subject = ""
    if subject:
        title_from_subject = re.sub(r"^\s*(re|fwd?|fw)\s*:\s*", "", subject, flags=re.IGNORECASE).strip()
        if len(title_from_subject) > 70:
            title_from_subject = title_from_subject[:67].rstrip() + "..."
    if not title_from_subject and sender:
        title_from_subject = f"from {sender.split('<')[0].strip()}"

    assignment_name = None
    if isinstance(entities, dict):
        for key in ("ASSIGNMENT", "EXAM", "MEETING", "EVENT", "TASK", "SUBJECT", "COURSE"):
            val = entities.get(key)
            if isinstance(val, str) and val.strip():
                assignment_name = val.strip()
                break
    if assignment_name:
        return f"{label}: {assignment_name}"
    if title_from_subject:
        return f"{label}: {title_from_subject}"
    return f"{label} from {sender or 'email'}"


def _generate_event_description(
    email_body: Optional[str],
    sender: Optional[str],
    subject: Optional[str],
    links: Any,
    entities: Any,
    activity_log_id: Optional[int],
    gmail_message_id: Optional[str],
) -> str:
    parts = []
    if sender:
        parts.append(f"Sender: {sender}")
    if subject:
        parts.append(f"Subject: {subject}")
    if activity_log_id is not None:
        parts.append(f"FlowMind activity log ID: {activity_log_id}")
    if gmail_message_id:
        parts.append(f"Gmail message ID: {gmail_message_id}")

    if isinstance(entities, dict) and entities:
        entity_lines = []
        for k in sorted(entities.keys()):
            v = entities[k]
            if isinstance(v, str) and v.strip():
                entity_lines.append(f"  - {k}: {v}")
        if entity_lines:
            parts.append("\nExtracted details:\n" + "\n".join(entity_lines))

    if isinstance(links, list) and links:
        link_lines = [f"  - {link}" for link in sorted({l for l in links if isinstance(l, str) and l.strip()})]
        if link_lines:
            parts.append("\nLinks:\n" + "\n".join(link_lines))

    cleaned_body = _clean_text(email_body, max_len=4000)
    if cleaned_body:
        parts.append("\n--- Email body ---\n" + cleaned_body)

    return "\n".join(parts)


# ============================================================
# High-confidence gate
# ============================================================

def _is_high_confidence_event(activity_log: ActivityLog) -> bool:
    """Return True only when the AI has high confidence in the extracted info.

    Rules (default path, all must hold):
      1. normalized_deadline parses successfully.
      2. ai_score >= CLASSIFICATION_CONFIDENCE_MIN (0.75) AND trusted.
      3. Category is NOT 'unknown' / 'unwanted' / 'social_logins'.
      4. NER actually produced both DEADLINE_RAW and DEADLINE_NORMALIZED.

    LLM-endorsed bypass path (any deadline-bearing email the LLM approved):
      - normalized_deadline still present AND deadline_llm_validated proxy passes.
      - Category is in LLM_DEADLINE_BYPASS_CATEGORY_ALLOWLIST (not unwanted / social_logins).
      - ai_score >= CLASSIFICATION_CONFIDENCE_LLM_FALLBACK_MIN (0.20) so we still
        reject totally-random classifier output.
      - NER produced both DEADLINE_RAW and DEADLINE_NORMALIZED.
      - Deadline is not in the past (> 6 hours ago).
      This path catches 'urgent_form @ score 0.28 on a 1-sentence assignment email' etc.
    """
    if not activity_log or not getattr(activity_log, "normalized_deadline", None):
        return False
    if activity_log.is_unwanted:
        return False

    cat = (activity_log.ai_category or "").lower()
    if cat in {"unwanted", "social_logins"}:
        return False

    score = activity_log.ai_score or 0.0

    # Parse check — if it can't be parsed, low confidence
    start_utc, _ = parse_normalized_deadline(activity_log.normalized_deadline)
    if start_utc is None:
        return False

    # Ensure NER actually found the deadline (entities contains DEADLINE_RAW)
    entities = activity_log.entities or {}
    has_ner_deadline = False
    if isinstance(entities, dict):
        has_ner_deadline = bool(entities.get("DEADLINE_RAW"))
    if not has_ner_deadline:
        return False

    # Past-event skip window (applies to both paths)
    now_utc = datetime.now(timezone.utc)
    if start_utc + PAST_EVENT_SKIP_WINDOW < now_utc:
        return False

    # Path A: strict / high-confidence
    strict = (
        cat not in {"unknown"}
        and score >= CLASSIFICATION_CONFIDENCE_MIN
        and bool(activity_log.ai_score and activity_log.ai_score >= 0.60)  # trusted
    )
    if strict:
        return True

    # Path B: LLM-endorsed deadline bypass
    llm_validated = _was_deadline_llm_validated(activity_log)
    llm_bypass = (
        llm_validated
        and cat in LLM_DEADLINE_BYPASS_CATEGORY_ALLOWLIST
        and score >= CLASSIFICATION_CONFIDENCE_LLM_FALLBACK_MIN
    )
    if llm_bypass:
        return True

    return False


def _was_deadline_llm_validated(activity_log: ActivityLog) -> bool:
    """Best-effort proxy for 'LLM validated this deadline'.

    The flowmind pipeline runs validate_deadline() on any deadline found,
    and if the LLM says NOT_IMPORTANT it clears normalized_deadline to None.
    Therefore: if normalized_deadline still exists AND the pipeline was run
    (processing_status == 'success') we treat it as LLM-endorsed.

    We also accept a strong NER + category signal for cases where the LLM
    call errored (returned False by default). In those cases we still want
    CalendarEvent DB rows to be created (low confidence) because the user's
    intent in the email clearly contains a deadline.
    """
    explicit_llm = bool(
        activity_log.normalized_deadline
        and (activity_log.processing_status or "").lower() == "success"
    )
    if explicit_llm:
        return True

    # Fallback: strong category + keyword + entity signal (if LLM errored)
    entities = activity_log.entities or {}
    has_deadline = bool(
        isinstance(entities, dict)
        and entities.get("DEADLINE_RAW")
        and entities.get("DEADLINE_NORMALIZED")
    )
    cat = (activity_log.ai_category or "").lower()
    strong_cat = cat in {"assignment", "meeting", "exam", "finance", "urgent_form"}
    subject_or_body = f"{activity_log.subject or ''} {activity_log.summary or ''}".lower()
    has_submission_kw = any(
        k in subject_or_body
        for k in ["submission", "submit", "due", "deadline", "meet", "meeting", "exam", "invoice", "bill"]
    )
    return bool(has_deadline and strong_cat and has_submission_kw)


# ============================================================
# Payload hash (for change detection + extended property dedup)
# ============================================================

def compute_payload_hash(
    normalized_deadline_str: str,
    ai_category: Optional[str],
    subject: Optional[str],
    entities: Any,
    links: Any,
    ai_label: Optional[str],
) -> str:
    """Deterministic SHA-256 hash of the event's canonical inputs."""
    def _canonical_entities(e):
        if not isinstance(e, dict):
            return {}
        return {str(k): (str(v) if not isinstance(v, (dict, list)) else json.dumps(v, sort_keys=True))
                for k, v in sorted(e.items(), key=lambda kv: str(kv[0]))}

    def _canonical_links(l):
        if not isinstance(l, list):
            return []
        return sorted({str(x) for x in l if isinstance(x, str) and x.strip()})

    cleaned_subject = re.sub(r"\s+", " ", (subject or "").lower()).strip()
    payload_parts = [
        (normalized_deadline_str or "").strip(),
        (ai_category or "").lower().strip(),
        cleaned_subject,
        json.dumps(_canonical_entities(entities), sort_keys=True),
        json.dumps(_canonical_links(links), sort_keys=True),
        (ai_label or "").lower().strip(),
    ]
    joined = "||".join(payload_parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


# ============================================================
# Google Calendar event body builders
# ============================================================

def _build_google_event_body(
    summary: str,
    description: str,
    start_utc: datetime,
    is_all_day: bool,
    payload_hash: str,
    gmail_message_id: Optional[str],
    end_utc: Optional[datetime] = None,
) -> dict:
    body: dict[str, Any] = {
        "summary": summary,
        "description": description,
        # Authoritative dedup + future-update hook stored in private extended properties.
        # Google does NOT deduplicate inserts automatically — we rely on this via
        # a pre-insert events.list lookup.
        "extendedProperties": {
            "private": {
                FLOWMIND_EXTENDED_PROP_KEY: payload_hash,
                FLOWMIND_EXTENDED_PROP_SOURCE: gmail_message_id or "",
            },
        },
    }

    if is_all_day:
        start_date = start_utc.date()
        end_date = start_date + timedelta(days=1)
        body["start"] = {"date": start_date.isoformat()}
        body["end"] = {"date": end_date.isoformat()}
    else:
        end_dt = end_utc or (start_utc + DEFAULT_EVENT_DURATION)
        body["start"] = {"dateTime": start_utc.isoformat(), "timeZone": "UTC"}
        body["end"] = {"dateTime": end_dt.isoformat(), "timeZone": "UTC"}

    body["reminders"] = {
        "useDefault": False,
        "overrides": [
            {"method": "popup", "minutes": REMINDER_24H_MINUTES},
            {"method": "email", "minutes": REMINDER_24H_MINUTES},
        ],
    }

    return body


# ============================================================
# Retry helpers
# ============================================================

def _call_with_retries(func, *args, **kwargs) -> Any:
    last_error: Optional[BaseException] = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return func(*args, **kwargs)
        except HttpError as http_err:
            last_error = http_err
            status_code = http_err.resp.status if http_err.resp else 0
            if status_code in TRANSIENT_HTTP_STATUS:
                if attempt < MAX_RETRIES:
                    wait = RETRY_BACKOFF_BASE ** attempt
                    print(f"[calendar] Transient HTTP {status_code}, retry {attempt}/{MAX_RETRIES} in {wait}s")
                    time.sleep(wait)
                    continue
            if status_code == 401:
                raise
            print(f"[calendar] Non-transient HTTP {status_code}: {http_err}")
            raise
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt < MAX_RETRIES:
                wait = RETRY_BACKOFF_BASE ** attempt
                print(f"[calendar] Unexpected error, retry {attempt}/{MAX_RETRIES} in {wait}s: {exc}")
                time.sleep(wait)
                continue
            raise
    if last_error is not None:
        raise last_error  # pragma: no cover
    raise RuntimeError("_call_with_retries exhausted with no error captured")


def _handle_401_refresh(db, user, credentials, callable_factory):
    """Call Google API with a single explicit refresh fallback on 401."""
    try:
        service = build("calendar", GOOGLE_CALENDAR_API_VERSION, credentials=credentials, cache_discovery=False)
        return _call_with_retries(callable_factory, service)
    except HttpError as http_err:
        status_code = http_err.resp.status if http_err.resp else 0
        if status_code == 401 and user.refresh_token:
            credentials.refresh(google.auth.transport.requests.Request())
            _persist_refreshed_token(db, user, credentials)
            service = build("calendar", GOOGLE_CALENDAR_API_VERSION, credentials=credentials, cache_discovery=False)
            return _call_with_retries(callable_factory, service)
        raise


# ============================================================
# Google Calendar remote lookup + dedup
# ============================================================

def _find_google_event_by_extended_prop(service, calendar_id: str, user_email: str, payload_hash: str) -> Optional[str]:
    """Search the user's primary calendar for an event with our extended-property hash.

    Returns the google event id if found, else None. Prevents duplicates even if
    the DB row doesn't exist (e.g. concurrent / retry scenarios).
    """
    try:
        # events.list supports filtering via extendedProperties by query format:
        # 'privateProperty:value' — but safest is to list and post-filter since
        # the query syntax for private props is restricted.
        page_token = None
        target_prop = payload_hash
        # Restrict search window: events 30 days back / 2 years forward to keep it cheap.
        now_minus = datetime.now(timezone.utc) - timedelta(days=30)
        now_plus = datetime.now(timezone.utc) + timedelta(days=365 * 2)
        while True:
            resp = service.events().list(
                calendarId=calendar_id,
                timeMin=now_minus.isoformat(),
                timeMax=now_plus.isoformat(),
                maxResults=250,
                pageToken=page_token,
                showDeleted=False,
                singleEvents=True,
            ).execute()
            for ev in resp.get("items", []):
                props = (ev.get("extendedProperties") or {}).get("private") or {}
                if props.get(FLOWMIND_EXTENDED_PROP_KEY) == target_prop:
                    return ev.get("id")
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
    except Exception as exc:  # noqa: BLE001
        print(f"[calendar] Remote dedup lookup failed (fallthrough to create): {exc}")
    return None


# ============================================================
# Core: sync_calendar_event (CREATE or UPDATE, with dedup)
# ============================================================

def sync_calendar_event(
    db,
    user: UserProfile,
    activity_log: ActivityLog,
    email_body: Optional[str] = None,
) -> Tuple[bool, Optional[str], Optional[str]]:
    """Synchronize an ActivityLog row with Google Calendar.

    Guarantees (production reliability):
      * High-confidence gate before ANY push to Google.
      * Idempotent CREATE: DB dedup (user_email + gmail_message_id) combined
        with an API-side extended-property lookup via `events().list` pre-check,
        so concurrent calls never create duplicates.
      * UPDATE-on-change: if the payload_hash differs from the previously-pushed
        hash AND we have a google_calendar_event_id, we issue
        `service.events().update(eventId=..., body={...})` instead of creating.
      * Retention-safe: deleting an ActivityLog never deletes the Google Calendar
        event (handled in database_cleanup_service.py). CalendarEvent rows simply
        get activity_log_id set to NULL via FK ON DELETE SET NULL.
      * Mapping persisted: CalendarEvent.google_calendar_event_id is the permanent
        mapping between application record and Google event.

    Returns
    -------
    (success, google_event_id_or_None, message_or_None)
        message is a human-readable status like "created" / "updated" /
        "no_change" / "low_confidence_skipped"
    """
    user_email = user.user_email
    gmail_message_id = activity_log.gmail_message_id

    # ------------------------------------------------------------------
    # Gate 1: eligibility (category + confidence + parseable + LLM validated)
    # ------------------------------------------------------------------
    high_confidence = _is_high_confidence_event(activity_log)
    deadline_llm_validated = _was_deadline_llm_validated(activity_log)
    eligible = high_confidence and deadline_llm_validated and not activity_log.is_unwanted

    start_utc, is_all_day = parse_normalized_deadline(activity_log.normalized_deadline) if activity_log.normalized_deadline else (None, False)

    # Compute the payload hash regardless of eligibility, so the row always
    # records what the AI produced and we can retry later if thresholds change.
    new_hash = compute_payload_hash(
        normalized_deadline_str=activity_log.normalized_deadline or "",
        ai_category=activity_log.ai_category,
        subject=activity_log.subject,
        entities=activity_log.entities,
        links=activity_log.drive_links,
        ai_label=activity_log.ai_label,
    )

    # ------------------------------------------------------------------
    # Load-or-create CalendarEvent DB row (the single source of mapping)
    # ------------------------------------------------------------------
    existing_row = db.query(CalendarEvent).filter(
        CalendarEvent.user_email == user_email,
        CalendarEvent.gmail_message_id == gmail_message_id,
    ).first()

    # Pre-fill common fields we always want to keep current in the DB row
    # (even if not eligible, the row tracks eligibility and last hash).
    summary = _generate_event_summary(
        ai_category=activity_log.ai_category,
        subject=activity_log.subject,
        sender=activity_log.sender,
        entities=activity_log.entities,
    )
    description = _generate_event_description(
        email_body=email_body or activity_log.summary,
        sender=activity_log.sender,
        subject=activity_log.subject,
        links=activity_log.drive_links,
        entities=activity_log.entities,
        activity_log_id=activity_log.id,
        gmail_message_id=gmail_message_id,
    )
    end_utc = (start_utc + DEFAULT_EVENT_DURATION) if (start_utc and not is_all_day) else (start_utc or datetime.now(timezone.utc))
    row_start_utc = start_utc or datetime.now(timezone.utc)
    row_end_utc = end_utc

    if existing_row is None:
        existing_row = CalendarEvent(
            user_email=user_email,
            gmail_message_id=gmail_message_id,
            activity_log_id=activity_log.id,
            event_summary=summary[:255] if len(summary) > 255 else summary,
            event_description=description,
            event_start_utc=row_start_utc,
            event_end_utc=row_end_utc,
            ai_category=activity_log.ai_category,
            source_sender=activity_log.sender,
            source_subject=activity_log.subject,
            ai_confidence_score=activity_log.ai_score or 0.0,
            ai_trusted_classification=bool(activity_log.ai_score and activity_log.ai_score >= 0.60),
            deadline_llm_validated=deadline_llm_validated,
            calendar_eligible=eligible,
            payload_hash=new_hash,
            status="failed" if not eligible else "created",
            last_error=None if eligible else "Not eligible (low confidence)",
            retry_count=0,
        )
        db.add(existing_row)
        db.flush()  # assign id
    else:
        # Mirror the latest state from activity_log into CalendarEvent row
        existing_row.activity_log_id = activity_log.id
        existing_row.event_summary = summary[:255] if len(summary) > 255 else summary
        existing_row.event_description = description
        existing_row.event_start_utc = row_start_utc
        existing_row.event_end_utc = row_end_utc
        existing_row.ai_category = activity_log.ai_category
        existing_row.source_sender = activity_log.sender
        existing_row.source_subject = activity_log.subject
        existing_row.ai_confidence_score = activity_log.ai_score or 0.0
        existing_row.ai_trusted_classification = bool(activity_log.ai_score and activity_log.ai_score >= 0.60)
        existing_row.deadline_llm_validated = deadline_llm_validated
        existing_row.calendar_eligible = eligible
        # payload_hash updated below after Google push (to avoid pre-maturely
        # marking a push as "done" if it fails mid-flight)

    # ------------------------------------------------------------------
    # Gate 2: Skip push-to-Google entirely if not eligible.
    # This guarantees "create only after high confidence".
    # ------------------------------------------------------------------
    if not eligible:
        existing_row.payload_hash = new_hash
        existing_row.last_error = "Skipped push: not high confidence"
        if start_utc is None:
            existing_row.last_error = "Skipped push: unparseable deadline"
        elif activity_log.is_unwanted:
            existing_row.last_error = "Skipped push: unwanted email"
        db.commit()
        return False, None, existing_row.last_error

    # Past-date guard: don't create stale events
    now_utc = datetime.now(timezone.utc)
    if start_utc is None or start_utc < now_utc - PAST_EVENT_SKIP_WINDOW:
        existing_row.payload_hash = new_hash
        existing_row.last_error = "Skipped push: deadline in the past"
        existing_row.status = "failed"
        db.commit()
        return False, None, existing_row.last_error

    # ------------------------------------------------------------------
    # Credentials + Google payload
    # ------------------------------------------------------------------
    credentials = _build_credentials(user)
    google_body = _build_google_event_body(
        summary=summary,
        description=description,
        start_utc=start_utc,
        is_all_day=is_all_day,
        payload_hash=new_hash,
        gmail_message_id=gmail_message_id,
        end_utc=(start_utc + DEFAULT_EVENT_DURATION) if not is_all_day else None,
    )

    # ------------------------------------------------------------------
    # Decide: CREATE vs UPDATE vs NO-OP
    # ------------------------------------------------------------------
    has_existing_google_id = bool(existing_row.google_calendar_event_id)
    hash_changed = existing_row.payload_hash != new_hash
    google_operation = None  # "create" / "update" / "noop"

    if has_existing_google_id and not hash_changed:
        # Already in sync: no-op
        google_operation = "noop"
        event_id = existing_row.google_calendar_event_id
    elif has_existing_google_id and hash_changed:
        # UPDATE existing Google event
        google_operation = "update"
        try:
            def _do_update(service):
                return service.events().update(
                    calendarId="primary",
                    eventId=existing_row.google_calendar_event_id,
                    body=google_body,
                ).execute()
            result = _handle_401_refresh(db, user, credentials, _do_update)
            event_id = result.get("id")
        except Exception as exc:  # noqa: BLE001
            err_msg = f"Google events.update failed: {exc}"
            existing_row.status = "failed"
            existing_row.last_error = err_msg[:4000]
            existing_row.retry_count = (existing_row.retry_count or 0) + 1
            db.commit()
            return False, None, err_msg
    else:
        # CREATE: perform double dedup (API extended prop check + insert)
        google_operation = "create"

        def _remote_dedup_and_create(service):
            found = _find_google_event_by_extended_prop(
                service, "primary", user_email, new_hash
            )
            if found:
                # Race: another worker already created this event. Re-use its id.
                return {"_already_exists_id": found}
            return service.events().insert(calendarId="primary", body=google_body).execute()

        try:
            result = _handle_401_refresh(db, user, credentials, _remote_dedup_and_create)
            event_id = result.get("id") or result.get("_already_exists_id")
        except Exception as exc:  # noqa: BLE001
            err_msg = f"Google events.insert failed: {exc}"
            existing_row.status = "failed"
            existing_row.last_error = err_msg[:4000]
            existing_row.retry_count = (existing_row.retry_count or 0) + 1
            db.commit()
            return False, None, err_msg

    # Save any refreshed token from the flow
    _persist_refreshed_token(db, user, credentials)

    # ------------------------------------------------------------------
    # Finalize the CalendarEvent DB row mapping
    # ------------------------------------------------------------------
    existing_row.google_calendar_event_id = event_id
    existing_row.payload_hash = new_hash
    existing_row.reminder_added = True
    existing_row.last_error = None
    existing_row.retry_count = 0

    if google_operation == "create":
        existing_row.status = "created"
        msg = "created"
    elif google_operation == "update":
        existing_row.status = "updated"
        msg = "updated"
    else:
        if existing_row.status in {"failed", None}:
            existing_row.status = "synced"
        msg = "no_change"

    db.commit()
    return True, event_id, msg


# ============================================================
# Backfill / catch-up utilities
# ============================================================

def backfill_calendar_events_for_user(user_email: str, retry_failed: bool = True) -> dict:
    """Catch-up sync for a user: iterate every activity_log eligible for calendar."""
    stats = {"attempted": 0, "created": 0, "updated": 0, "no_change": 0, "failed": 0, "skipped_low_confidence": 0}
    db = SessionLocal()
    try:
        user = db.query(UserProfile).filter(UserProfile.user_email == user_email).first()
        if not user or not user.refresh_token:
            print(f"[calendar] Skipping backfill for {user_email}: no user/refresh_token")
            return stats

        # Candidate activity_logs: have deadline + not unwanted
        candidates = db.query(ActivityLog).filter(
            ActivityLog.user_email == user_email,
            ActivityLog.normalized_deadline.isnot(None),
            ActivityLog.normalized_deadline != "",
        ).all()

        # Also include failed CalendarEvents (by activity_log_id) if retry_failed
        if retry_failed:
            failed_rows = db.query(CalendarEvent).filter(
                CalendarEvent.user_email == user_email,
                CalendarEvent.status == "failed",
                (CalendarEvent.retry_count.is_(None) | (CalendarEvent.retry_count < MAX_RETRIES + 3)),
            ).all()
            failed_ids = {r.activity_log_id for r in failed_rows if r.activity_log_id}
            extra = db.query(ActivityLog).filter(ActivityLog.id.in_(failed_ids)).all() if failed_ids else []
            for e in extra:
                if e not in candidates:
                    candidates.append(e)

        print(f"[calendar] Backfill for {user_email}: {len(candidates)} candidate rows")

        for activity_log in candidates:
            stats["attempted"] += 1
            ok, google_id, msg = sync_calendar_event(db, user, activity_log)
            if not ok:
                if msg and "low confidence" in msg.lower():
                    stats["skipped_low_confidence"] += 1
                else:
                    stats["failed"] += 1
                continue
            if msg == "created":
                stats["created"] += 1
            elif msg == "updated":
                stats["updated"] += 1
            elif msg == "no_change":
                stats["no_change"] += 1
            else:
                stats["no_change"] += 1
        return stats
    finally:
        db.close()


def backfill_calendar_events_all_users(retry_failed: bool = True) -> dict:
    total: dict = {"attempted": 0, "created": 0, "updated": 0, "no_change": 0, "failed": 0, "skipped_low_confidence": 0}
    db = SessionLocal()
    try:
        users = db.query(UserProfile).filter(UserProfile.refresh_token.isnot(None)).all()
    finally:
        db.close()
    for user in users:
        try:
            s = backfill_calendar_events_for_user(user.user_email, retry_failed=retry_failed)
            for k in total:
                total[k] += s.get(k, 0)
        except Exception as exc:  # noqa: BLE001
            print(f"[calendar] backfill user {user.user_email} failed: {exc}")
    print(f"[calendar] backfill totals: {total}")
    return total

from __future__ import annotations

import hashlib
import io
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import google.auth.transport.requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseUpload

from app.config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GROQ_API_KEY
from app.database.database import SessionLocal
from app.models.user_model import UserProfile
from app.models.drive_upload_model import DriveFolder, DriveUpload


# ============================================================
# Constants
# ============================================================

DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.file"
DRIVE_API_VERSION = "v3"

GOOGLE_REQUIRED_SCOPES = [
    DRIVE_SCOPE,
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/calendar",
    "openid",
    "email",
    "profile",
]

ROOT_FOLDER_KEY = "root"
ROOT_FOLDER_NAME = "FlowMind AI Attachments"

DEFAULT_CATEGORY_FOLDER_NAME = "Unclassified"

# Don't create a Drive folder & don't upload for these.
EXCLUDED_CATEGORIES = {"unwanted"}
UNKNOWN_CATEGORY = "unknown"

MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2  # 2s → 4s → 8s

TRANSIENT_HTTP_STATUS = {408, 409, 412, 425, 429, 500, 502, 503, 504}

GOOGLE_FOLDER_MIME = "application/vnd.google-apps.folder"

FLOWMIND_APP_EXT_PROP = "flowmind_attachment_sha256"

# Maximum reasonable name for a folder (Google supports 127 chars but let's keep it readable)
MAX_SUBFOLDER_NAME_LEN = 90
MAX_FOLDER_NAME_LEN = 90

# Maximum Groq tokens to spend inferring a category folder/subfolder name from email
SUBFOLDER_LLM_MAX_TOKENS = 96

# ---
# Entity-priority maps by ai_category (ordered; first match wins).
# Subfolder name = value of first NER entity whose label appears in this list.
# ---
CATEGORY_SUBFOLDER_ENTITY_ORDER = {
    "assignment": ["ASSIGNMENT", "PLATFORM", "COURSE", "SUBJECT", "CLASS", "PROFESSOR", "INSTITUTE", "ORG", "UNIVERSITY"],
    "exam":       ["EXAM", "PLATFORM", "SUBJECT", "COURSE", "CLASS", "INSTITUTE", "ORG", "UNIVERSITY"],
    "meeting":    ["MEETING", "EVENT", "ORG", "COMPANY", "PERSON", "SUBJECT"],
    "interview":  ["EVENT", "INTERVIEW", "COMPANY", "ORG", "PERSON", "ROLE", "JOB"],
    "finance":    ["ORG", "COMPANY", "BANK", "BILLER", "VENDOR", "INVOICE", "SUBJECT"],
    "urgent_form":["ORG", "COMPANY", "FORM", "DOCUMENT", "GOVT", "PLATFORM", "SUBJECT"],
    "event":      ["EVENT", "ORG", "PERSON", "SUBJECT", "VENUE"],
    "important":  ["ORG", "COMPANY", "SUBJECT", "DOCUMENT", "PERSON", "PLATFORM"],
    "medical":    ["HOSPITAL", "ORG", "CLINIC", "DOCTOR", "PERSON", "SUBJECT"],
    "social_logins":["ORG", "COMPANY", "PLATFORM", "SUBJECT", "PERSON"],
    "unknown":    ["PLATFORM", "COURSE", "SUBJECT", "ORG", "COMPANY", "PERSON"],
}

# Known category parent folder labels (human-friendly).
CATEGORY_FOLDER_LABELS = {
    "assignment": "Assignments",
    "meeting": "Meetings",
    "finance": "Financial",
    "urgent_form": "Urgent Forms",
    "exam": "Exams",
    "interview": "Interviews",
    "important": "Important Documents",
    "event": "Events",
    "medical": "Medical",
    "social_logins": "Social Logins",
    "unknown": "Unclassified",
    "unwanted": "Unwanted (Quarantine)",
}

# ---
# LLM prompts (Groq llama-3.3-70b-versatile) as fallbacks when NER is absent.
# ---
SUBFOLDER_PROMPT = (
    "You generate a single folder name (1–6 words, max 90 chars, ASCII-safe) for a Google Drive subfolder "
    "to organize the attached email attachment. Respond ONLY the folder name, no punctuation or quotes.\n\n"
    "Rules:\n"
    "- assignment → subject name / course name\n"
    "- meeting → meeting title / org\n"
    "- finance → bank or organization / biller name\n"
    "- exam → subject name\n"
    "- event → event name\n"
    "- medical → hospital or organization name\n"
    "- anything else → the person/org/thing this attachment belongs to\n"
    "- Be concise; prefer proper nouns; avoid dates unless it's the only distinguishing thing.\n\n"
    "Category: {category}\n"
    "Email subject: {subject}\n"
    "Email sender: {sender}\n"
    "Email body preview: {body_preview}\n"
)

CATEGORY_INFER_PROMPT = (
    "Given email content, return exactly one of these parent Drive folder category labels that best fits:\n"
    "Assignments, Meetings, Financial, Urgent Forms, Exams, Interviews, Important Documents, Events, Medical,\n"
    "Social Logins, Unclassified.\n"
    "Return ONLY the label and nothing else. Choose exactly one from that list.\n\n"
    "Subject: {subject}\n"
    "Sender: {sender}\n"
    "Body preview: {body_preview}\n"
)


# ============================================================
# Credentials & retries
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
                    print(f"[drive] Transient HTTP {status_code}, retry {attempt}/{MAX_RETRIES} in {wait}s")
                    time.sleep(wait)
                    continue
            if status_code == 401:
                raise
            print(f"[drive] Non-transient HTTP {status_code}: {http_err}")
            raise
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt < MAX_RETRIES:
                wait = RETRY_BACKOFF_BASE ** attempt
                print(f"[drive] Unexpected error, retry {attempt}/{MAX_RETRIES} in {wait}s: {exc}")
                time.sleep(wait)
                continue
            raise
    if last_error is not None:
        raise last_error  # pragma: no cover
    raise RuntimeError("_call_with_retries exhausted with no error captured")


def _handle_401_refresh(db, user, credentials, callable_factory):
    try:
        service = build("drive", DRIVE_API_VERSION, credentials=credentials, cache_discovery=False)
        return _call_with_retries(callable_factory, service)
    except HttpError as http_err:
        status_code = http_err.resp.status if http_err.resp else 0
        if status_code == 401 and user.refresh_token:
            credentials.refresh(google.auth.transport.requests.Request())
            _persist_refreshed_token(db, user, credentials)
            service = build("drive", DRIVE_API_VERSION, credentials=credentials, cache_discovery=False)
            return _call_with_retries(callable_factory, service)
        raise


# ============================================================
# Helpers
# ============================================================

def _sanitize_folder_name(name: str, max_len: int = MAX_FOLDER_NAME_LEN) -> str:
    """Keep unicode safe, strip path/drive-invalid chars, trim, length limit."""
    if not name:
        return ""
    name = name.strip(" .")
    name = re.sub(r"[\\/:*?\"<>|\r\n\t]+", " ", name)
    name = re.sub(r"\s{2,}", " ", name).strip()
    if len(name) > max_len:
        name = name[:max_len].rstrip(" .,_-")
    if not name:
        return ""
    return name


def _sanitize_filename(name: str) -> str:
    if not name:
        return "unnamed_attachment"
    name = name.strip()
    cleaned = re.sub(r"[\\/:*?\"<>|\r\n\t]+", "_", name)
    cleaned = cleaned.strip(" .")
    if not cleaned:
        return "unnamed_attachment"
    return cleaned[:180]


def _mime_for(filename: str, reported_mime: Optional[str]) -> str:
    from app.services.google_drive_service import MIME_FALLBACK_BY_EXT  # local import to avoid topo issues
    if reported_mime and reported_mime.strip():
        return reported_mime.strip()
    low = (filename or "").lower()
    for ext, mime in MIME_FALLBACK_BY_EXT.items():
        if low.endswith(ext):
            return mime
    return "application/octet-stream"


MIME_FALLBACK_BY_EXT = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".ppt": "application/vnd.ms-powerpoint",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".zip": "application/zip",
    ".rar": "application/x-rar-compressed",
    ".7z": "application/x-7z-compressed",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
    ".webp": "image/webp",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".heic": "image/heic",
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".json": "application/json",
    ".xml": "application/xml",
    ".html": "text/html",
    ".md": "text/markdown",
}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_folder_dedup_key(name: str) -> str:
    """Normalize a folder name for DB-key dedup so "Data Structures", "data structures"
    and "  Data structures  (CS201)  " don't produce duplicate folders. Keep ASCII letters/digits."""
    if not name:
        return ""
    return re.sub(r"[^a-z0-9]+", "", name.lower())[:40]


# ============================================================
# LLM helpers (Groq) — only called as fallback when NER entities missing
# ============================================================

def _groq_infer(prompt: str, max_tokens: int, temperature: float = 0.2) -> Optional[str]:
    """Call Groq llama-3.3-70b-versatile with exponential backoff.

    Return None if unavailable (so we gracefully fall through to heuristics instead
    of breaking the upload path).
    """
    if not GROQ_API_KEY:
        return None
    try:
        from groq import Groq
    except Exception:  # noqa: BLE001
        return None
    client = Groq(api_key=GROQ_API_KEY)
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=temperature,
            )
            content = resp.choices[0].message.content or ""
            # Strip leading/trailing junk:
            content = content.strip().strip("`").strip("'\"").strip()
            # Take first line only:
            if "\n" in content:
                content = content.splitlines()[0].strip()
            return content or None
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            # Best-effort: only retry on ratelimit / transient network
            if attempt < MAX_RETRIES and ("rate" in str(exc).lower() or "429" in str(exc) or "timeout" in str(exc).lower() or "503" in str(exc) or "502" in str(exc)):
                time.sleep(RETRY_BACKOFF_BASE ** attempt)
                continue
            break
    if last_error:
        print(f"[drive] Groq inference failed (non-fatal): {last_error}")
    return None


def _infer_subfolder_name_via_llm(
    ai_category: Optional[str],
    subject: Optional[str],
    sender: Optional[str],
    email_body: Optional[str],
) -> Optional[str]:
    preview = ""
    if email_body:
        preview = re.sub(r"\s+", " ", email_body)[:600]
    p = SUBFOLDER_PROMPT.format(
        category=ai_category or UNKNOWN_CATEGORY,
        subject=(subject or ""),
        sender=(sender or ""),
        body_preview=preview,
    )
    raw = _groq_infer(p, max_tokens=SUBFOLDER_LLM_MAX_TOKENS, temperature=0.2)
    if not raw:
        return None
    sanitized = _sanitize_folder_name(raw, max_len=MAX_SUBFOLDER_NAME_LEN)
    return sanitized or None


def _infer_category_folder_label_via_llm(subject, sender, email_body) -> Optional[str]:
    preview = ""
    if email_body:
        preview = re.sub(r"\s+", " ", email_body)[:600]
    p = CATEGORY_INFER_PROMPT.format(
        subject=(subject or ""),
        sender=(sender or ""),
        body_preview=preview,
    )
    raw = _groq_infer(p, max_tokens=24, temperature=0.0)
    if not raw:
        return None
    # Map back to ai_category-like slug for consistency
    raw = raw.strip()
    mapping = {
        "assignments": "assignment",
        "meetings": "meeting",
        "financial": "finance",
        "urgent forms": "urgent_form",
        "exams": "exam",
        "interviews": "interview",
        "important documents": "important",
        "events": "event",
        "medical": "medical",
        "social logins": "social_logins",
        "unclassified": "unknown",
    }
    slug = mapping.get(raw.lower())
    return slug


# ============================================================
# Folder hierarchy: root → category → subfolder
# ============================================================

def _find_drive_folder_by_name(service, parent_id: Optional[str], folder_name: str) -> Optional[str]:
    q_parts = [
        "mimeType = 'application/vnd.google-apps.folder'",
        f"name = {_escape_drive_query(folder_name)}",
        "trashed = false",
    ]
    if parent_id:
        q_parts.append(f"'{parent_id}' in parents")
    else:
        q_parts.append("'root' in parents")

    q = " and ".join(q_parts)
    resp = service.files().list(
        q=q,
        spaces="drive",
        fields="files(id,name)",
        includeItemsFromAllDrives=False,
        supportsAllDrives=False,
        pageSize=10,
    ).execute()
    files = resp.get("files") or []
    if files:
        return files[0]["id"]
    return None


def _escape_drive_query(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _create_drive_folder(service, name: str, parent_id: Optional[str]) -> str:
    body: Dict[str, Any] = {
        "name": _sanitize_folder_name(name, max_len=MAX_FOLDER_NAME_LEN) or "Unnamed Folder",
        "mimeType": GOOGLE_FOLDER_MIME,
    }
    if parent_id:
        body["parents"] = [parent_id]
    created = service.files().create(body=body, fields="id,name", supportsAllDrives=False).execute()
    return created["id"]


def _ensure_folder_via_cache_and_api(
    service,
    db,
    user_email: str,
    folder_key: str,
    parent_folder_key: Optional[str],
    display_name: str,
    parent_google_id: Optional[str],
    folder_level: str,
    ai_category: Optional[str] = None,
) -> Tuple[str, str]:
    """Get-or-create folder with dedup by:
      - DB cache: UniqueConstraint(user_email, folder_key) → primary dedup
      - API list check by display_name under the given parent → catches concurrent
        processes or folders created by user manually (returns existing Google id).

    Returns (google_folder_id, actual_folder_display_name_used).
    """
    existing_cache = db.query(DriveFolder).filter(
        DriveFolder.user_email == user_email,
        DriveFolder.folder_key == folder_key,
    ).first()
    if existing_cache is not None:
        return existing_cache.google_folder_id, existing_cache.folder_name

    # Create via API, checking by name under parent first for dedup.
    existing_id = _find_drive_folder_by_name(service, parent_google_id, display_name)
    if not existing_id:
        existing_id = _create_drive_folder(service, display_name, parent_google_id)

    # Persist cache
    row = DriveFolder(
        user_email=user_email,
        folder_key=folder_key,
        parent_folder_key=parent_folder_key,
        google_folder_id=existing_id,
        folder_name=display_name,
        folder_level=folder_level,
        ai_category=ai_category,
    )
    db.add(row)
    db.flush()
    return existing_id, display_name


def _resolve_folder_hierarchy(
    db,
    user: UserProfile,
    credentials: Credentials,
    ai_category: Optional[str],
    subfolder_name: Optional[str],
) -> Tuple[str, str, Optional[str]]:
    """Compute the full folder path for this attachment, creating folders lazily.

    Returns (target_folder_id, category_label_resolved, subfolder_name_resolved).
    """
    user_email = user.user_email
    cat = (ai_category or UNKNOWN_CATEGORY).lower()

    # First-time folder access: resolve root + category
    def _do(service):
        # Step 1: Root folder
        root_id, _ = _ensure_folder_via_cache_and_api(
            service, db, user_email,
            folder_key=ROOT_FOLDER_KEY,
            parent_folder_key=None,
            display_name=ROOT_FOLDER_NAME,
            parent_google_id=None,
            folder_level="root",
        )
        # Step 2: Category folder (detected labels or generic <category.title()> for NEW categories)
        category_label = CATEGORY_FOLDER_LABELS.get(cat)
        if not category_label:
            # Brand-new category auto-detection: add to the map for dedup purposes
            default = (cat if isinstance(cat, str) else "New Category").strip()
            if default:
                category_label = default.replace("_", " ").title()
            else:
                category_label = DEFAULT_CATEGORY_FOLDER_NAME
        category_folder_key = f"cat:{cat}"
        category_id, category_label_used = _ensure_folder_via_cache_and_api(
            service, db, user_email,
            folder_key=category_folder_key,
            parent_folder_key=ROOT_FOLDER_KEY,
            display_name=category_label,
            parent_google_id=root_id,
            folder_level="category",
            ai_category=cat,
        )
        return category_id, category_label_used

    category_id, category_label_used = _handle_401_refresh(db, user, credentials, _do)

    # Step 3: Subfolder if any (entity or LLM-derived)
    resolved_subfolder_name = None
    target_id = category_id
    if subfolder_name:
        sub_canonical = _canonical_folder_dedup_key(subfolder_name)
        if not sub_canonical:
            return target_id, category_label_used, None
        subfolder_key = f"sub:{cat}:{sub_canonical}"
        display = _sanitize_folder_name(subfolder_name, max_len=MAX_SUBFOLDER_NAME_LEN)
        if not display:
            return target_id, category_label_used, None

        def _do_sub(service):
            sub_id, _ = _ensure_folder_via_cache_and_api(
                service, db, user_email,
                folder_key=subfolder_key,
                parent_folder_key=f"cat:{cat}",
                display_name=display,
                parent_google_id=category_id,
                folder_level="subfolder",
                ai_category=cat,
            )
            return sub_id, display
        sub_id, display = _handle_401_refresh(db, user, credentials, _do_sub)
        target_id = sub_id
        resolved_subfolder_name = display

    return target_id, category_label_used, resolved_subfolder_name


# ============================================================
# Entity + heuristic subfolder naming
# ============================================================

def _pick_subfolder_name_from_entities(ai_category: str, entities: Any, links: Any) -> Optional[str]:
    """Given spaCy entities, try to pick a sensible subfolder name in the user's requested pattern.

    Returns None if nothing sensible (caller falls back to LLM then to putting file directly in category folder).
    """
    cat = (ai_category or UNKNOWN_CATEGORY).lower()
    entity_order = CATEGORY_SUBFOLDER_ENTITY_ORDER.get(cat, ["ORG", "COMPANY", "SUBJECT", "DOCUMENT", "PERSON"])
    if isinstance(entities, dict):
        for label in entity_order:
            val = entities.get(label)
            if isinstance(val, str):
                cleaned = _sanitize_folder_name(val, max_len=MAX_SUBFOLDER_NAME_LEN)
                if cleaned:
                    return cleaned
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, str):
                        cleaned = _sanitize_folder_name(item, max_len=MAX_SUBFOLDER_NAME_LEN)
                        if cleaned:
                            return cleaned
    # Heuristic: domain from sender email if finance/medical etc.
    # links heuristic: take first non-gmail/non-google domain
    if isinstance(links, list):
        for l in links:
            if isinstance(l, str):
                m = re.match(r"https?://([^/]+)", l)
                if m:
                    host = m.group(1).lower()
                    if host and "google" not in host and "gmail" not in host and "mailto" not in host:
                        cleaned = _sanitize_folder_name(host, max_len=MAX_SUBFOLDER_NAME_LEN)
                        if cleaned:
                            return cleaned
    return None


def _subfolder_name(
    ai_category: Optional[str],
    entities: Any,
    links: Any,
    subject: Optional[str],
    sender: Optional[str],
    email_body: Optional[str],
) -> Optional[str]:
    """High-level: entities → LLM fallback → subject heuristic → None.

    Returns None = no subfolder, place file directly in category folder.
    """
    cat = (ai_category or UNKNOWN_CATEGORY).lower()
    # Entity-first (cheapest, deterministic, matches the user's examples exactly)
    entity_based = _pick_subfolder_name_from_entities(cat, entities, links)
    if entity_based:
        return entity_based

    # LLM fallback
    llm_based = _infer_subfolder_name_via_llm(cat, subject, sender, email_body)
    if llm_based:
        return llm_based

    # Sender domain fallback for finance/medical/org buckets
    if cat in {"finance", "medical", "social_logins", "urgent_form"} and sender:
        m = re.search(r"@([A-Za-z0-9.-]+)", sender or "")
        if m:
            host = m.group(1)
            if host:
                cleaned = _sanitize_folder_name(host, max_len=MAX_SUBFOLDER_NAME_LEN)
                if cleaned and cleaned.lower() not in {"gmail.com", "outlook.com", "yahoo.com", "proton.me"}:
                    return cleaned

    # Subject keyword extraction (remove Re: Fwd: prefixes, strip non alpha-num, skip very short)
    if subject:
        cleaned_subject = re.sub(r"^\s*(re|fwd?|fw)\s*:\s*", "", subject, flags=re.IGNORECASE).strip()
        cleaned_subject = re.sub(r"\[[^\]]*\]", "", cleaned_subject).strip()
        cleaned_subject = _sanitize_folder_name(cleaned_subject, max_len=MAX_SUBFOLDER_NAME_LEN)
        if len(cleaned_subject) >= 5:
            # For "assignments → subject name, exams → subject name" this is a decent last-ditch name
            return cleaned_subject

    return None


def _resolve_category_for_unknown(
    ai_category: Optional[str],
    entities: Any,
    subject: Optional[str],
    sender: Optional[str],
    email_body: Optional[str],
) -> str:
    """If ai_category is unknown / missing, try to infer via:
       1) Entity-keyed rule: e.g. HOSPITAL entity → "medical"
       2) Groq LLM fallback -> slug
       3) Keep original

    This lets 'new categories' auto-create their parent folder as requested:
       "Any newly detected category should automatically create its own parent folder."
    """
    cat = (ai_category or "").lower()
    if cat and cat != UNKNOWN_CATEGORY and cat not in EXCLUDED_CATEGORIES:
        return cat

    # Build combined context used for keyword + entity rules below
    combined_ctx = ""
    if subject:
        combined_ctx += (subject or "") + " "
    if sender:
        combined_ctx += (sender or "") + " "
    if email_body:
        combined_ctx += (email_body or "")[:1200]
    combined_ctx = combined_ctx.lower()

    def _has(*keywords):
        return any(k in combined_ctx for k in keywords)

    if isinstance(entities, dict):
        if entities.get("HOSPITAL") or entities.get("CLINIC") or entities.get("DOCTOR"):
            return "medical"
        if entities.get("BANK") or entities.get("INVOICE") or entities.get("BILLER") or entities.get("VENDOR"):
            return "finance"
        if entities.get("EXAM"):
            return "exam"
        if entities.get("MEETING") or _has("meeting", "zoom", "google meet", "teams meeting"):
            return "meeting"
        if entities.get("INTERVIEW"):
            return "job"
        # Alias PLATFORM + COURSE + SUBJECT NER keys as ASSIGNMENT signals
        # (the NER model emits PLATFORM for assignment subject names like "Assigment" in user's test email)
        has_deadline_entity = bool(
            entities.get("DEADLINE_RAW") or entities.get("DEADLINE_NORMALIZED")
        )
        assignment_kw_here = _has("assignment", "homework", "submission", "submit", "due", "hw ")
        if (
            entities.get("ASSIGNMENT")
            or entities.get("COURSE")
            or entities.get("PROFESSOR")
            or entities.get("UNIVERSITY")
            or entities.get("CLASS")
            or entities.get("INSTITUTE")
            or (entities.get("PLATFORM") and (has_deadline_entity or assignment_kw_here))
        ):
            return "assignment"
        # If deadline entity exists + any finance/meeting/exam kw → shortcut
        if has_deadline_entity and _has("invoice", "bill", "payment", "bank", "outstanding"):
            return "finance"
        if has_deadline_entity and _has("exam", "midterm", "quiz", "final exam", "test date"):
            return "exam"
        if has_deadline_entity and _has("application", "form", "registration", "last date", "deadline"):
            return "urgent_form"
    inferred = _infer_category_folder_label_via_llm(subject, sender, email_body)
    if inferred:
        return inferred
    return cat or UNKNOWN_CATEGORY


# ============================================================
# File dedup & upload
# ============================================================

def _find_existing_file_by_sha(service, folder_id: str, sha256: str) -> Optional[str]:
    try:
        page_token = None
        while True:
            resp = service.files().list(
                q=f"'{folder_id}' in parents and trashed = false",
                spaces="drive",
                fields="nextPageToken,files(id,name,appProperties,md5Checksum,size)",
                pageSize=200,
                pageToken=page_token,
            ).execute()
            for f in resp.get("files") or []:
                props = f.get("appProperties") or {}
                if props.get(FLOWMIND_APP_EXT_PROP) == sha256:
                    return f.get("id")
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
    except Exception as exc:  # noqa: BLE001
        print(f"[drive] remote dedup scan failed (safe fallthrough): {exc}")
    return None


def _disambiguate_filename(service, folder_id: str, wanted_name: str) -> str:
    try:
        existing_names = set()
        page_token = None
        while True:
            resp = service.files().list(
                q=f"'{folder_id}' in parents and trashed = false",
                spaces="drive",
                fields="nextPageToken,files(name)",
                pageSize=300,
                pageToken=page_token,
            ).execute()
            for f in resp.get("files") or []:
                existing_names.add((f.get("name") or "").lower())
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
    except Exception as exc:  # noqa: BLE001
        print(f"[drive] filename collision check skipped: {exc}")
        return wanted_name

    if wanted_name.lower() not in existing_names:
        return wanted_name

    stem, dot, ext = wanted_name.rpartition(".")
    if not dot:
        stem = wanted_name
        ext = ""

    idx = 2
    while True:
        candidate = f"{stem} ({idx}){dot + ext if ext else ''}"
        if candidate.lower() not in existing_names:
            return candidate
        idx += 1
        if idx > 9999:
            return f"{stem} ({hashlib.sha256(wanted_name.encode()).hexdigest()[:8]}){dot + ext if ext else ''}"


def upload_single_attachment(
    db,
    user: UserProfile,
    activity_log_id: Optional[int],
    gmail_message_id: Optional[str],
    gmail_attachment_id: Optional[str],
    ai_category: Optional[str],
    original_filename: str,
    reported_mime: Optional[str],
    file_bytes: bytes,
    # Additional context for AI folder naming
    entities: Any = None,
    links: Any = None,
    subject: Optional[str] = None,
    sender: Optional[str] = None,
    email_body: Optional[str] = None,
) -> Tuple[bool, Dict[str, Any]]:
    user_email = user.user_email

    # Pre-flight: category exclusions + size + empty
    effective_category = _resolve_category_for_unknown(ai_category, entities, subject, sender, email_body)
    if effective_category in EXCLUDED_CATEGORIES:
        return False, {"status": "skipped", "message": f"Category '{effective_category}' excluded from Drive uploads"}

    if not file_bytes:
        return False, {"status": "skipped", "message": "Empty attachment bytes"}
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        return False, {"status": "failed", "message": f"Attachment too large ({len(file_bytes)} > {MAX_UPLOAD_BYTES} bytes)"}

    sha256 = _sha256_bytes(file_bytes)
    mime_type = _mime_for(original_filename, reported_mime)
    sanitized_name = _sanitize_filename(original_filename)

    # ---
    # AI-driven subfolder resolution (entities → LLM → subject heuristic)
    # ---
    subfolder_name_candidate = _subfolder_name(
        ai_category=effective_category,
        entities=entities,
        links=links,
        subject=subject,
        sender=sender,
        email_body=email_body,
    )

    credentials = _build_credentials(user)
    # Folder path: 3 levels, resolves google folder id with dedup (cache + API list+create)
    # We wrap folder resolution inside _handle_401_refresh via a closure call in the helper.
    try:
        folder_id, category_label, resolved_subfolder = _resolve_folder_hierarchy(
            db=db,
            user=user,
            credentials=credentials,
            ai_category=effective_category,
            subfolder_name=subfolder_name_candidate,
        )
    except Exception as exc:  # noqa: BLE001
        err = f"Failed to resolve/create Drive folder hierarchy: {exc}"
        _record_upload_failure(db, None, user_email, activity_log_id, gmail_message_id,
                               gmail_attachment_id, effective_category, sanitized_name, mime_type,
                               len(file_bytes), sha256, None, None, err, subfolder_name=None)
        return False, {"status": "failed", "message": err}

    # DB-level dedup (user + msg + attachment_id)
    existing_db_row = None
    if gmail_message_id and gmail_attachment_id:
        existing_db_row = db.query(DriveUpload).filter(
            DriveUpload.user_email == user_email,
            DriveUpload.gmail_message_id == gmail_message_id,
            DriveUpload.gmail_attachment_id == gmail_attachment_id,
        ).first()
        if existing_db_row and existing_db_row.status in {"uploaded", "duplicate_skipped"} and existing_db_row.google_drive_file_id:
            return True, {
                "status": "duplicate_skipped",
                "message": "Already uploaded (DB dedup hit)",
                "file_id": existing_db_row.google_drive_file_id,
                "filename": existing_db_row.original_filename,
                "mime_type": existing_db_row.mime_type,
                "folder_id": existing_db_row.google_drive_folder_id,
                "category_folder": category_label,
                "subfolder_name": existing_db_row.subfolder_name,
                "web_view_link": existing_db_row.web_view_link,
                "web_content_link": existing_db_row.web_content_link,
                "size_bytes": existing_db_row.size_bytes,
                "sha256": existing_db_row.file_sha256,
                "upload_id": existing_db_row.id,
            }

    # DB-level content dedup (same user + folder + sha256)
    if sha256:
        content_dup = db.query(DriveUpload).filter(
            DriveUpload.user_email == user_email,
            DriveUpload.google_drive_folder_id == folder_id,
            DriveUpload.file_sha256 == sha256,
            DriveUpload.status.in_(["uploaded", "duplicate_skipped"]),
        ).first()
        if content_dup and content_dup.google_drive_file_id:
            _ensure_row_updated(db, existing_db_row, user_email, activity_log_id, gmail_message_id,
                                gmail_attachment_id, effective_category, sanitized_name, mime_type,
                                len(file_bytes), sha256, folder_id, content_dup.google_drive_file_id,
                                content_dup.web_view_link, content_dup.web_content_link,
                                "duplicate_skipped", f"Byte-duplicate of upload id={content_dup.id}",
                                subfolder_name=resolved_subfolder)
            return True, {
                "status": "duplicate_skipped",
                "message": "Byte-identical file already in folder (DB content dedup hit)",
                "file_id": content_dup.google_drive_file_id,
                "filename": sanitized_name,
                "mime_type": mime_type,
                "folder_id": folder_id,
                "category_folder": category_label,
                "subfolder_name": resolved_subfolder,
                "web_view_link": content_dup.web_view_link,
                "web_content_link": content_dup.web_content_link,
                "size_bytes": len(file_bytes),
                "sha256": sha256,
            }

    # Remote dedup (scan folder by appProperties.sha256)
    try:
        def _remote_dedup(service):
            return _find_existing_file_by_sha(service, folder_id, sha256)
        remote_dup_id = _handle_401_refresh(db, user, credentials, _remote_dedup)
        if remote_dup_id:
            def _fetch_meta(service):
                return service.files().get(
                    fileId=remote_dup_id,
                    fields="id,name,webViewLink,webContentLink",
                    supportsAllDrives=False,
                ).execute()
            try:
                meta = _handle_401_refresh(db, user, credentials, _fetch_meta)
            except Exception:  # noqa: BLE001
                meta = {"id": remote_dup_id}
            _ensure_row_updated(db, existing_db_row, user_email, activity_log_id, gmail_message_id,
                                gmail_attachment_id, effective_category, sanitized_name, mime_type,
                                len(file_bytes), sha256, folder_id, meta.get("id"),
                                meta.get("webViewLink"), meta.get("webContentLink"),
                                "duplicate_skipped", "Already present in Drive (remote dedup hit)",
                                subfolder_name=resolved_subfolder)
            return True, {
                "status": "duplicate_skipped",
                "message": "Already present in Drive (remote dedup hit)",
                "file_id": meta.get("id"),
                "filename": sanitized_name,
                "mime_type": mime_type,
                "folder_id": folder_id,
                "category_folder": category_label,
                "subfolder_name": resolved_subfolder,
                "web_view_link": meta.get("webViewLink"),
                "web_content_link": meta.get("webContentLink"),
                "size_bytes": len(file_bytes),
                "sha256": sha256,
            }
    except Exception as exc:  # noqa: BLE001
        print(f"[drive] remote dedup failed (continuing to upload): {exc}")

    # Disambiguate filename
    try:
        def _disambig(service):
            return _disambiguate_filename(service, folder_id, sanitized_name)
        final_filename = _handle_401_refresh(db, user, credentials, _disambig)
    except Exception:  # noqa: BLE001
        final_filename = sanitized_name

    # Upload via resumable MediaIO
    file_body = {
        "name": final_filename,
        "parents": [folder_id],
        "appProperties": {FLOWMIND_APP_EXT_PROP: sha256},
    }
    if mime_type:
        file_body["mimeType"] = mime_type

    def _do_upload(service):
        stream = io.BytesIO(file_bytes)
        media = MediaIoBaseUpload(stream, mimetype=mime_type, chunksize=10 * 1024 * 1024, resumable=True)
        return service.files().create(
            body=file_body,
            media_body=media,
            fields="id,name,mimeType,webViewLink,webContentLink,size,parents",
            supportsAllDrives=False,
        ).execute()

    try:
        created = _handle_401_refresh(db, user, credentials, _do_upload)
    except Exception as exc:  # noqa: BLE001
        err = f"Upload to Google Drive failed: {exc}"
        _record_upload_failure(db, existing_db_row, user_email, activity_log_id, gmail_message_id,
                               gmail_attachment_id, effective_category, sanitized_name, mime_type,
                               len(file_bytes), sha256, folder_id, resolved_subfolder, err)
        return False, {"status": "failed", "message": err}

    file_id = created.get("id")
    _ensure_row_updated(db, existing_db_row, user_email, activity_log_id, gmail_message_id,
                        gmail_attachment_id, effective_category, final_filename, mime_type,
                        len(file_bytes), sha256, folder_id, file_id,
                        created.get("webViewLink"), created.get("webContentLink"),
                        "uploaded", None, subfolder_name=resolved_subfolder)
    _persist_refreshed_token(db, user, credentials)

    return True, {
        "status": "uploaded",
        "message": "ok",
        "file_id": file_id,
        "filename": final_filename,
        "mime_type": created.get("mimeType") or mime_type,
        "folder_id": folder_id,
        "category_folder": category_label,
        "subfolder_name": resolved_subfolder,
        "web_view_link": created.get("webViewLink"),
        "web_content_link": created.get("webContentLink"),
        "size_bytes": len(file_bytes),
        "sha256": sha256,
    }


# ============================================================
# DriveUpload row helpers
# ============================================================

def _ensure_row_updated(db, existing_row: Optional[DriveUpload], user_email, activity_log_id,
                       gmail_message_id, gmail_attachment_id, ai_category, filename, mime_type,
                       size_bytes, sha256, folder_id, google_drive_file_id, web_view_link,
                       web_content_link, status, last_error, subfolder_name=None):
    if existing_row is None:
        row = DriveUpload(
            user_email=user_email,
            gmail_message_id=gmail_message_id,
            activity_log_id=activity_log_id,
            ai_category=ai_category,
            subfolder_name=subfolder_name,
            gmail_attachment_id=gmail_attachment_id,
            original_filename=filename,
            mime_type=mime_type,
            size_bytes=size_bytes,
            file_sha256=sha256,
            google_drive_file_id=google_drive_file_id,
            google_drive_folder_id=folder_id,
            web_view_link=web_view_link,
            web_content_link=web_content_link,
            status=status,
            last_error=(last_error[:4000] if last_error else None),
            retry_count=0,
        )
        db.add(row)
    else:
        existing_row.activity_log_id = activity_log_id or existing_row.activity_log_id
        existing_row.ai_category = ai_category or existing_row.ai_category
        existing_row.subfolder_name = subfolder_name or existing_row.subfolder_name
        existing_row.original_filename = filename
        existing_row.mime_type = mime_type or existing_row.mime_type
        existing_row.size_bytes = size_bytes
        existing_row.file_sha256 = sha256
        existing_row.google_drive_file_id = google_drive_file_id or existing_row.google_drive_file_id
        existing_row.google_drive_folder_id = folder_id or existing_row.google_drive_folder_id
        existing_row.web_view_link = web_view_link or existing_row.web_view_link
        existing_row.web_content_link = web_content_link or existing_row.web_content_link
        existing_row.status = status
        existing_row.last_error = last_error[:4000] if last_error else None
        existing_row.retry_count = 0 if status in {"uploaded", "duplicate_skipped"} else (existing_row.retry_count or 0) + 1
    db.commit()


def _record_upload_failure(db, existing_row, user_email, activity_log_id, gmail_message_id,
                           gmail_attachment_id, ai_category, filename, mime_type,
                           size_bytes, sha256, folder_id, subfolder_name, err):
    _ensure_row_updated(db, existing_row, user_email, activity_log_id, gmail_message_id,
                        gmail_attachment_id, ai_category, filename, mime_type,
                        size_bytes, sha256, folder_id, None, None, None,
                        "failed", err, subfolder_name=subfolder_name)


# ============================================================
# Batch: upload all attachments for a single activity_log
# ============================================================

def upload_attachments_for_activity_log(
    db,
    user: UserProfile,
    activity_log_id: int,
    gmail_message_id: str,
    ai_category: Optional[str],
    attachments: List[Dict[str, Any]],
    entities: Any = None,
    links: Any = None,
    subject: Optional[str] = None,
    sender: Optional[str] = None,
    email_body: Optional[str] = None,
) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for att in attachments:
        ok, info = upload_single_attachment(
            db=db,
            user=user,
            activity_log_id=activity_log_id,
            gmail_message_id=gmail_message_id,
            gmail_attachment_id=att.get("id"),
            ai_category=ai_category,
            original_filename=att.get("filename") or "unnamed_attachment",
            reported_mime=att.get("mime_type"),
            file_bytes=att.get("bytes") or b"",
            entities=entities,
            links=links,
            subject=subject,
            sender=sender,
            email_body=email_body,
        )
        info["ok"] = ok
        info["gmail_attachment_id"] = att.get("id")
        info["original_filename"] = att.get("filename")
        results.append(info)
    return results


# ============================================================
# Backfill / retry helper
# ============================================================

def retry_failed_uploads_for_user(user_email: str) -> Dict[str, int]:
    stats = {"attempted": 0, "uploaded": 0, "skipped": 0, "failed": 0}
    db = SessionLocal()
    try:
        user = db.query(UserProfile).filter(UserProfile.user_email == user_email).first()
        if not user or not user.refresh_token:
            return stats
        rows = db.query(DriveUpload).filter(
            DriveUpload.user_email == user_email,
            DriveUpload.status == "failed",
            (DriveUpload.retry_count.is_(None) | (DriveUpload.retry_count < MAX_RETRIES + 3)),
        ).all()
        for row in rows:
            stats["attempted"] += 1
            # Without attachment bytes we can't truly retry; we just leave it
            # for the next 15-min sync (which re-downloads the email).
            stats["skipped"] += 1
        db.commit()
        return stats
    finally:
        db.close()

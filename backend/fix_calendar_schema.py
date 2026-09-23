
from sqlalchemy import text
from app.database.database import engine

COLUMN_STMTS = [
    # calendar_events - critical columns
    ("calendar_events", "gmail_message_id", "VARCHAR"),
    ("calendar_events", "activity_log_id", "INTEGER REFERENCES activity_logs(id) ON DELETE SET NULL"),
    ("calendar_events", "google_calendar_event_id", "VARCHAR"),
    ("calendar_events", "event_summary", "VARCHAR NOT NULL DEFAULT ''"),
    ("calendar_events", "event_description", "TEXT"),
    ("calendar_events", "event_start_utc", "TIMESTAMPTZ"),
    ("calendar_events", "event_end_utc", "TIMESTAMPTZ"),
    ("calendar_events", "ai_category", "VARCHAR"),
    ("calendar_events", "source_sender", "VARCHAR"),
    ("calendar_events", "source_subject", "VARCHAR"),
    ("calendar_events", "reminder_added", "BOOLEAN DEFAULT FALSE"),
    ("calendar_events", "ai_confidence_score", "DOUBLE PRECISION"),
    ("calendar_events", "ai_trusted_classification", "BOOLEAN DEFAULT FALSE"),
    ("calendar_events", "deadline_llm_validated", "BOOLEAN DEFAULT FALSE"),
    ("calendar_events", "calendar_eligible", "BOOLEAN DEFAULT FALSE NOT NULL"),
    ("calendar_events", "payload_hash", "VARCHAR(64)"),
    ("calendar_events", "status", "VARCHAR NOT NULL DEFAULT 'created'"),
    ("calendar_events", "last_error", "TEXT"),
    ("calendar_events", "retry_count", "INTEGER DEFAULT 0"),
    ("calendar_events", "created_at", "TIMESTAMPTZ DEFAULT NOW()"),
    ("calendar_events", "updated_at", "TIMESTAMPTZ"),

    # drive_uploads - critical columns (referenced in cleanup)
    ("drive_uploads", "gmail_message_id", "VARCHAR"),
    ("drive_uploads", "activity_log_id", "INTEGER REFERENCES activity_logs(id) ON DELETE SET NULL"),
]


def column_exists(conn, table: str, col: str) -> bool:
    row = conn.execute(text(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_name = :t AND column_name = :c"
    ), {"t": table, "c": col}).fetchone()
    return row is not None


def main():
    print("=== Fixing calendar_events schema (gmail_message_id + friends)...")
    added = 0
    skipped = 0

    with engine.connect() as conn:
        # 1. Add missing columns individually
        for table, col, dtype in COLUMN_STMTS:
            trans = conn.begin()
            try:
                if column_exists(conn, table, col):
                    skipped += 1
                    print(f"SKIP (exists): {table}.{col}")
                else:
                    conn.execute(text(
                        f"ALTER TABLE {table} ADD COLUMN {col} {dtype}"
                    ))
                    trans.commit()
                    added += 1
                    print(f"ADDED: {table}.{col} {dtype}")
                    continue
                trans.commit()
            except Exception as e:
                trans.rollback()
                print(f"ERR  : {table}.{col}: {str(e).splitlines()[0]}")

        # 2. Ensure indexes on gmail_message_id for fast lookups
        index_stmts = [
            "CREATE INDEX IF NOT EXISTS ix_calendar_events_gmail_message_id ON calendar_events(gmail_message_id)",
            "CREATE INDEX IF NOT EXISTS ix_drive_uploads_gmail_message_id ON drive_uploads(gmail_message_id)",
        ]
        for stmt in index_stmts:
            trans = conn.begin()
            try:
                conn.execute(text(stmt))
                trans.commit()
                print(f"INDEX OK: {stmt}")
            except Exception as e:
                trans.rollback()
                print(f"INDEX SKIP: {str(e).splitlines()[0]}")

    print(f"\n=== Done: {added} column(s) added, {skipped} already existed ===")


if __name__ == "__main__":
    main()

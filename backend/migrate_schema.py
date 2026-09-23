
from sqlalchemy import text
from app.database.database import engine

STATEMENTS = [
    # =========================
    # calendar_events table
    # =========================
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS gmail_message_id VARCHAR",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS activity_log_id INTEGER REFERENCES activity_logs(id) ON DELETE SET NULL",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS google_calendar_event_id VARCHAR",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS event_summary VARCHAR NOT NULL DEFAULT ''",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS event_description TEXT",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS event_start_utc TIMESTAMPTZ",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS event_end_utc TIMESTAMPTZ",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS ai_category VARCHAR",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS source_sender VARCHAR",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS source_subject VARCHAR",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS reminder_added BOOLEAN DEFAULT FALSE",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS ai_confidence_score DOUBLE PRECISION",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS ai_trusted_classification BOOLEAN DEFAULT FALSE",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS deadline_llm_validated BOOLEAN DEFAULT FALSE",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS calendar_eligible BOOLEAN DEFAULT FALSE NOT NULL",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS payload_hash VARCHAR(64)",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS status VARCHAR NOT NULL DEFAULT 'created'",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS last_error TEXT",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS retry_count INTEGER DEFAULT 0",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW()",
    "ALTER TABLE calendar_events ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ",

    # Fix event_summary NOT NULL with default: remove default after backfill-safe add
    # (already added above with default)

    # =========================
    # drive_folders table
    # =========================
    "CREATE TABLE IF NOT EXISTS drive_folders ("
    "id SERIAL PRIMARY KEY, "
    "user_email VARCHAR NOT NULL, "
    "folder_key VARCHAR NOT NULL, "
    "parent_folder_key VARCHAR, "
    "google_folder_id VARCHAR NOT NULL, "
    "folder_name VARCHAR NOT NULL, "
    "folder_level VARCHAR, "
    "ai_category VARCHAR, "
    "created_at TIMESTAMPTZ DEFAULT NOW(), "
    "updated_at TIMESTAMPTZ"
    ")",
    # drive_folders indexes/constraints
    "ALTER TABLE drive_folders DROP CONSTRAINT IF EXISTS uq_drive_folder_user_key",
    "ALTER TABLE drive_folders ADD CONSTRAINT uq_drive_folder_user_key UNIQUE (user_email, folder_key)",
    "CREATE INDEX IF NOT EXISTS ix_drive_folders_user_email ON drive_folders(user_email)",
    "CREATE INDEX IF NOT EXISTS ix_drive_folders_folder_key ON drive_folders(folder_key)",
    "CREATE INDEX IF NOT EXISTS ix_drive_folders_parent_folder_key ON drive_folders(parent_folder_key)",
    "CREATE INDEX IF NOT EXISTS ix_drive_folders_google_folder_id ON drive_folders(google_folder_id)",
    "CREATE INDEX IF NOT EXISTS ix_drive_folders_folder_level ON drive_folders(folder_level)",
    "CREATE INDEX IF NOT EXISTS ix_drive_folders_ai_category ON drive_folders(ai_category)",

    # =========================
    # drive_uploads table
    # =========================
    "CREATE TABLE IF NOT EXISTS drive_uploads ("
    "id SERIAL PRIMARY KEY, "
    "user_email VARCHAR NOT NULL, "
    "gmail_message_id VARCHAR, "
    "activity_log_id INTEGER REFERENCES activity_logs(id) ON DELETE SET NULL, "
    "ai_category VARCHAR, "
    "subfolder_name VARCHAR, "
    "gmail_attachment_id VARCHAR, "
    "original_filename VARCHAR NOT NULL, "
    "mime_type VARCHAR, "
    "size_bytes BIGINT, "
    "file_sha256 VARCHAR(64), "
    "google_drive_file_id VARCHAR, "
    "google_drive_folder_id VARCHAR, "
    "web_view_link VARCHAR, "
    "web_content_link VARCHAR, "
    "status VARCHAR NOT NULL DEFAULT 'uploaded', "
    "last_error TEXT, "
    "retry_count INTEGER DEFAULT 0, "
    "created_at TIMESTAMPTZ DEFAULT NOW(), "
    "updated_at TIMESTAMPTZ"
    ")",
    # drive_uploads indexes/constraints
    "ALTER TABLE drive_uploads DROP CONSTRAINT IF EXISTS uq_drive_upload_user_msg_att",
    "ALTER TABLE drive_uploads ADD CONSTRAINT uq_drive_upload_user_msg_att UNIQUE (user_email, gmail_message_id, gmail_attachment_id)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_user_email ON drive_uploads(user_email)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_gmail_message_id ON drive_uploads(gmail_message_id)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_activity_log_id ON drive_uploads(activity_log_id)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_ai_category ON drive_uploads(ai_category)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_subfolder_name ON drive_uploads(subfolder_name)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_gmail_attachment_id ON drive_uploads(gmail_attachment_id)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_original_filename ON drive_uploads(original_filename)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_file_sha256 ON drive_uploads(file_sha256)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_google_drive_file_id ON drive_uploads(google_drive_file_id)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_google_drive_folder_id ON drive_uploads(google_drive_folder_id)",
    "CREATE INDEX IF NOT EXISTS ix_drive_uploads_status ON drive_uploads(status)",
    "CREATE INDEX IF NOT EXISTS ix_drive_upload_user_sha_folder ON drive_uploads(user_email, file_sha256, google_drive_folder_id)",
    "CREATE INDEX IF NOT EXISTS ix_drive_upload_user_status ON drive_uploads(user_email, status)",

    # =========================
    # calendar_events indexes & constraints (after columns exist)
    # =========================
    "ALTER TABLE calendar_events DROP CONSTRAINT IF EXISTS uq_calendar_user_gmail",
    "ALTER TABLE calendar_events ADD CONSTRAINT uq_calendar_user_gmail UNIQUE (user_email, gmail_message_id)",
    "CREATE INDEX IF NOT EXISTS ix_calendar_events_user_email ON calendar_events(user_email)",
    "CREATE INDEX IF NOT EXISTS ix_calendar_events_gmail_message_id ON calendar_events(gmail_message_id)",
    "CREATE INDEX IF NOT EXISTS ix_calendar_events_activity_log_id ON calendar_events(activity_log_id)",
    "CREATE INDEX IF NOT EXISTS ix_calendar_events_google_calendar_event_id ON calendar_events(google_calendar_event_id)",
    "CREATE INDEX IF NOT EXISTS ix_calendar_user_status ON calendar_events(user_email, status)",
    "CREATE INDEX IF NOT EXISTS ix_calendar_start_utc ON calendar_events(event_start_utc)",
    "CREATE INDEX IF NOT EXISTS ix_calendar_eligible_user ON calendar_events(calendar_eligible, user_email)",
    "CREATE INDEX IF NOT EXISTS ix_calendar_events_payload_hash ON calendar_events(payload_hash)",
    "CREATE INDEX IF NOT EXISTS ix_calendar_events_status ON calendar_events(status)",

    # =========================
    # user_profiles additional columns
    # =========================
    "ALTER TABLE user_profiles ADD COLUMN IF NOT EXISTS full_name VARCHAR",
    "ALTER TABLE user_profiles ADD COLUMN IF NOT EXISTS phone VARCHAR",
    "ALTER TABLE user_profiles ADD COLUMN IF NOT EXISTS address VARCHAR",
    "ALTER TABLE user_profiles ADD COLUMN IF NOT EXISTS date_of_birth VARCHAR",
    "ALTER TABLE user_profiles ADD COLUMN IF NOT EXISTS occupation VARCHAR",
    "ALTER TABLE user_profiles ADD COLUMN IF NOT EXISTS company VARCHAR",
    "ALTER TABLE user_profiles ADD COLUMN IF NOT EXISTS last_fetched_email_timestamp TIMESTAMPTZ",
    "ALTER TABLE user_profiles ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW()",
    "ALTER TABLE user_profiles ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ",
    "CREATE INDEX IF NOT EXISTS ix_user_profiles_user_email ON user_profiles(user_email)",

    # =========================
    # activity_logs additional columns
    # =========================
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS user_email VARCHAR",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS gmail_message_id VARCHAR",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS drive_links TEXT",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS has_attachment BOOLEAN DEFAULT FALSE",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS attachment_types VARCHAR",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS ai_label VARCHAR",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS ai_score DOUBLE PRECISION",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS ai_category VARCHAR",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS entities TEXT",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS normalized_deadline VARCHAR",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS is_unwanted BOOLEAN DEFAULT FALSE",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS is_important BOOLEAN DEFAULT FALSE",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS processing_status VARCHAR",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW()",
    "ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ",
    "CREATE INDEX IF NOT EXISTS ix_activity_logs_user_email ON activity_logs(user_email)",
    "CREATE INDEX IF NOT EXISTS ix_activity_logs_gmail_message_id ON activity_logs(gmail_message_id)",
    "CREATE INDEX IF NOT EXISTS ix_activity_logs_ai_category ON activity_logs(ai_category)",
    "CREATE INDEX IF NOT EXISTS ix_activity_logs_created_at ON activity_logs(created_at)",

    # =========================
    # notifications additional columns
    # =========================
    "ALTER TABLE notifications ADD COLUMN IF NOT EXISTS gmail_message_id VARCHAR",
    "ALTER TABLE notifications ADD COLUMN IF NOT EXISTS deadline_date VARCHAR",
    "ALTER TABLE notifications ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW()",
    "ALTER TABLE notifications ADD COLUMN IF NOT EXISTS is_read BOOLEAN DEFAULT FALSE",
    "CREATE INDEX IF NOT EXISTS ix_notifications_user_email ON notifications(user_email)",
    "CREATE INDEX IF NOT EXISTS ix_notifications_gmail_message_id ON notifications(gmail_message_id)",

    # =========================
    # recommendations additional columns
    # =========================
    "ALTER TABLE recommendations ADD COLUMN IF NOT EXISTS user_email VARCHAR",
    "ALTER TABLE recommendations ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW()",
    "CREATE INDEX IF NOT EXISTS ix_recommendations_user_email ON recommendations(user_email)",
]


def main():
    print("=== Running schema migration...")
    ok_count = 0
    skip_count = 0
    # Run each statement in its own transaction (commit per statement)
    # so a single failure never aborts subsequent work.
    with engine.connect() as conn:
        for i, stmt in enumerate(STATEMENTS, 1):
            trans = conn.begin()
            try:
                conn.execute(text(stmt))
                trans.commit()
                ok_count += 1
                print(f"OK [{i}/{len(STATEMENTS)}]: {stmt[:80]}...")
            except Exception as e:
                trans.rollback()
                skip_count += 1
                msg = str(e).splitlines()[0] if str(e) else repr(e)
                print(f"SKIP [{i}/{len(STATEMENTS)}]: {msg}")
    print(f"\n=== Schema migration completed: {ok_count} applied, {skip_count} skipped ===")


if __name__ == "__main__":
    main()

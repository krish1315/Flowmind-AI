from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, ForeignKey, UniqueConstraint, Index, Float
from sqlalchemy.sql import func

from app.database.database import Base


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(Integer, primary_key=True, index=True)

    user_email = Column(String, index=True, nullable=False)

    gmail_message_id = Column(String, index=True, nullable=True)

    activity_log_id = Column(Integer, ForeignKey("activity_logs.id", ondelete="SET NULL"), nullable=True, index=True)

    google_calendar_event_id = Column(String, index=True, nullable=True)

    event_summary = Column(String, nullable=False)
    event_description = Column(Text, nullable=True)

    event_start_utc = Column(DateTime(timezone=True), nullable=False)
    event_end_utc = Column(DateTime(timezone=True), nullable=False)

    ai_category = Column(String, nullable=True)
    source_sender = Column(String, nullable=True)
    source_subject = Column(String, nullable=True)

    reminder_added = Column(Boolean, default=False)

    # --- High-confidence gating fields ---
    # Classification model confidence (post validate_prediction threshold)
    ai_confidence_score = Column(Float, nullable=True)
    ai_trusted_classification = Column(Boolean, default=False)
    # True if the LLM validate_deadline() call explicitly accepted this deadline
    deadline_llm_validated = Column(Boolean, default=False)
    # Combined gate: only events with calendar_eligible=True are ever pushed to Google
    calendar_eligible = Column(Boolean, default=False, nullable=False, index=True)

    # --- Change-detection: SHA-256 over the normalized event payload we last pushed ---
    # payload = (normalized_deadline_iso + category + cleaned_subject +
    #            sorted_entities_json + sorted_links_json + ai_label)
    payload_hash = Column(String(64), index=True, nullable=True)

    status = Column(String, default="created", nullable=False, index=True)  # created / synced / updated / failed / deleted_app_only
    last_error = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint('user_email', 'gmail_message_id', name='uq_calendar_user_gmail'),
        Index('ix_calendar_user_status', 'user_email', 'status'),
        Index('ix_calendar_start_utc', 'event_start_utc'),
        Index('ix_calendar_eligible_user', 'calendar_eligible', 'user_email'),
    )

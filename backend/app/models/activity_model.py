from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime
from sqlalchemy.sql import func
from sqlalchemy import Float, JSON

from app.database.database import Base


class ActivityLog(Base):

    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)

    sender = Column(String)

    subject = Column(String)

    date = Column(String)

    summary = Column(Text)

    drive_links = Column(JSON)

    has_attachment = Column(Boolean)

    attachment_types = Column(String)

    # AI fields

    ai_label = Column(String)

    ai_score = Column(Float)

    ai_category = Column(String)

    entities = Column(JSON)

    normalized_deadline = Column(String)

    is_unwanted = Column(Boolean, default=False)

    is_important = Column(Boolean, default=False)

    processing_status = Column(String)

    gmail_message_id = Column(String)
    user_email = Column(String, index=True)
    
    # Timestamp for when email was added to DB (classification date)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
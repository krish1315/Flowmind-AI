from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime
from sqlalchemy.sql import func
from app.database.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String, unique=True, index=True)
    full_name = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    address = Column(Text, nullable=True)
    date_of_birth = Column(String, nullable=True)
    occupation = Column(String, nullable=True)
    company = Column(String, nullable=True)
    # New fields for auto sync
    access_token = Column(Text, nullable=True)
    refresh_token = Column(Text, nullable=True)
    login_timestamp = Column(DateTime(timezone=True), server_default=func.now())
    last_fetched_email_timestamp = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String, index=True)
    gmail_message_id = Column(String, nullable=True, index=True)
    title = Column(String)
    message = Column(Text)
    type = Column(String, default="info")
    read = Column(Boolean, default=False)
    deadline_date = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

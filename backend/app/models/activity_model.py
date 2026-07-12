from sqlalchemy import Column, Integer, String, Boolean

from app.database.database import Base


class ActivityLog(Base):

    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)

    sender = Column(String)

    subject = Column(String)

    date = Column(String)

    has_attachment = Column(Boolean)

    attachment_types = Column(String)
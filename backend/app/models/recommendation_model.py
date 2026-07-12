from sqlalchemy import Column, Integer, String, Boolean

from app.database.database import Base


class Recommendation(Base):

    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)

    workflow_type = Column(String)

    sender = Column(String)

    confidence_score = Column(Integer)

    suggestion = Column(String)

    approved = Column(Boolean, default=False)
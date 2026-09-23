from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, UniqueConstraint, Index, BigInteger
from sqlalchemy.sql import func

from app.database.database import Base


class DriveFolder(Base):
    """Cached Drive folder IDs in a nested hierarchy.

    Hierarchy (each level cached via folder_key uniqueness per user):
        "root"                 (folder_key='root', parent_folder_key=NULL)
            <ai_category>      (folder_key='cat:<ai_category>', parent_folder_key='root')
                <subfolder>    (folder_key='sub:<ai_category>:<canonicalized name>',
                                  parent_folder_key='cat:<ai_category>')

    Example user "krish@...":
        DriveFolder(user_email=..., folder_key='root', google_folder_id='<F>', folder_name='FlowMind AI Attachments')
        DriveFolder(user_email=..., folder_key='cat:assignment', parent_folder_key='root',
                    folder_name='Assignments', google_folder_id='<F2>')
        DriveFolder(user_email=..., folder_key='sub:assignment:data structures cs 201',
                    parent_folder_key='cat:assignment',
                    folder_name='Data Structures (CS 201)', google_folder_id='<F3>')
    """
    __tablename__ = "drive_folders"

    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String, index=True, nullable=False)

    folder_key = Column(String, nullable=False, index=True)
    parent_folder_key = Column(String, nullable=True, index=True)

    google_folder_id = Column(String, nullable=False, index=True)
    folder_name = Column(String, nullable=False)

    # Denormalized, used for quick filtering:
    #   "root" / "category" / "subfolder"
    folder_level = Column(String, index=True, nullable=True)
    # For category folders, store the ai_category so new detected categories are obvious
    ai_category = Column(String, index=True, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("user_email", "folder_key", name="uq_drive_folder_user_key"),
    )


class DriveUpload(Base):
    """Individual attachment uploads → Google Drive file mapping + dedup."""
    __tablename__ = "drive_uploads"

    id = Column(Integer, primary_key=True, index=True)

    user_email = Column(String, index=True, nullable=False)
    gmail_message_id = Column(String, index=True, nullable=True)
    activity_log_id = Column(Integer, ForeignKey("activity_logs.id", ondelete="SET NULL"), nullable=True, index=True)

    ai_category = Column(String, index=True, nullable=True)
    # Name of the entity-derived subfolder we placed this file in (for quick introspection)
    subfolder_name = Column(String, index=True, nullable=True)

    # Source attachment identifiers (from Gmail part)
    gmail_attachment_id = Column(String, index=True, nullable=True)
    original_filename = Column(String, nullable=False, index=True)
    mime_type = Column(String, nullable=True)
    size_bytes = Column(BigInteger, nullable=True)

    # Dedup: SHA-256 over file bytes
    file_sha256 = Column(String(64), index=True, nullable=True)

    google_drive_file_id = Column(String, index=True, nullable=True)
    google_drive_folder_id = Column(String, index=True, nullable=True)
    web_view_link = Column(String, nullable=True)
    web_content_link = Column(String, nullable=True)

    status = Column(String, default="uploaded", nullable=False, index=True)
    last_error = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("user_email", "gmail_message_id", "gmail_attachment_id", name="uq_drive_upload_user_msg_att"),
        Index("ix_drive_upload_user_sha_folder", "user_email", "file_sha256", "google_drive_folder_id", unique=False),
        Index("ix_drive_upload_status", "user_email", "status"),
    )

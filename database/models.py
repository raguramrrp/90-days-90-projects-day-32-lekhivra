"""Database models and session initialization for LEKHIVRA."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker

from config.settings import DB_PATH, ensure_storage_dirs


def utc_now() -> datetime:
    """Return current UTC timestamp (naive UTC for SQLite compatibility)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    """SQLAlchemy declarative base."""


class Document(Base):
    """Represents an uploaded document and its latest OCR processing summary."""

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    original_path = Column(String(500), nullable=False)
    thumbnail_path = Column(String(500), nullable=True)
    file_extension = Column(String(20), nullable=False)
    file_size_bytes = Column(Integer, nullable=False, default=0)
    category = Column(String(80), nullable=False, default="General")
    page_count = Column(Integer, nullable=False, default=1)

    ocr_engine = Column(String(80), nullable=False, default="Tesseract OCR (Local)")
    recognition_mode = Column(String(80), nullable=False, default="Handwriting Recognition")
    language = Column(String(40), nullable=False, default="eng")
    preprocessing_preset = Column(String(80), nullable=False, default="Handwritten Notes")
    preprocessing_options_json = Column(Text, nullable=False, default="{}")

    status = Column(String(40), nullable=False, default="Waiting")
    error_message = Column(Text, nullable=True)
    processing_time_sec = Column(Float, nullable=True)

    ai_text = Column(Text, nullable=False, default="")
    corrected_text = Column(Text, nullable=False, default="")
    is_corrected = Column(Boolean, nullable=False, default=False)
    extracted_fields_json = Column(Text, nullable=False, default="{}")

    uploaded_at = Column(DateTime, nullable=False, default=utc_now)
    processed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    pages = relationship(
        "DocumentPage",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentPage.page_number",
    )
    corrections = relationship(
        "CorrectionHistory",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="CorrectionHistory.created_at.desc()",
    )


class DocumentPage(Base):
    """Represents a single rendered page of a document."""

    __tablename__ = "document_pages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    page_number = Column(Integer, nullable=False)
    original_image_path = Column(String(500), nullable=False)
    processed_image_path = Column(String(500), nullable=True)
    ai_text = Column(Text, nullable=False, default="")
    corrected_text = Column(Text, nullable=False, default="")
    processing_time_sec = Column(Float, nullable=True)
    status = Column(String(40), nullable=False, default="Waiting")
    error_message = Column(Text, nullable=True)

    document = relationship("Document", back_populates="pages")


class CorrectionHistory(Base):
    """Audit log of manual transcription edits per document/page."""

    __tablename__ = "correction_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    page_number = Column(Integer, nullable=False, default=1)
    previous_text = Column(Text, nullable=False, default="")
    updated_text = Column(Text, nullable=False, default="")
    editor_name = Column(String(120), nullable=False, default="User")
    created_at = Column(DateTime, nullable=False, default=utc_now)

    document = relationship("Document", back_populates="corrections")


class BatchJobItem(Base):
    """Tracks multi-file batch processing runs and individual document queue items."""

    __tablename__ = "batch_job_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(String(64), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    filename = Column(String(255), nullable=False)
    page_count = Column(Integer, nullable=False, default=1)
    status = Column(String(40), nullable=False, default="Queued")
    duration_sec = Column(Float, nullable=True)
    warning_or_error = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    completed_at = Column(DateTime, nullable=True)


class Notification(Base):
    """Real application event notifications stored in SQLite."""

    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(180), nullable=False)
    message = Column(Text, nullable=False)
    level = Column(String(30), nullable=False, default="info")
    is_read = Column(Boolean, nullable=False, default=False)
    document_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)


class AppSetting(Base):
    """Key-value persisted application settings."""

    __tablename__ = "app_settings"

    key = Column(String(100), primary_key=True)
    value = Column(Text, nullable=False, default="")
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)


_engine_cache: dict[str, tuple[object, sessionmaker]] = {}


def get_session_factory(db_path: Optional[Path] = None) -> sessionmaker[Session]:
    """Create or retrieve cached SQLAlchemy engine and session factory."""
    ensure_storage_dirs()
    target_path = Path(db_path) if db_path else DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    key = str(target_path.resolve())

    if key not in _engine_cache:
        engine = create_engine(
            f"sqlite:///{key}",
            connect_args={"check_same_thread": False},
            future=True,
        )
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
        _engine_cache[key] = (engine, factory)
    return _engine_cache[key][1]


def init_db(db_path: Optional[Path] = None) -> None:
    """Ensure all database tables exist."""
    get_session_factory(db_path)

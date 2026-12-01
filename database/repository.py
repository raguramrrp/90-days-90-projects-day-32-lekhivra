"""Database repository operations for LEKHIVRA."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import func, or_

from config.settings import DEFAULT_APP_SETTINGS
from database.models import (
    AppSetting,
    BatchJobItem,
    CorrectionHistory,
    Document,
    DocumentPage,
    Notification,
    get_session_factory,
    utc_now,
)


def create_document(
    filename: str,
    original_path: str,
    file_extension: str,
    file_size_bytes: int,
    category: str = "General",
    page_count: int = 1,
    thumbnail_path: Optional[str] = None,
    ocr_engine: str = "Tesseract OCR (Local)",
    recognition_mode: str = "Handwriting Recognition",
    language: str = "eng",
    preprocessing_preset: str = "Handwritten Notes",
    preprocessing_options: Optional[dict[str, Any]] = None,
    status: str = "Waiting",
    uploaded_at: Optional[datetime] = None,
    db_path: Optional[Path] = None,
) -> Document:
    """Create a new document record."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        doc = Document(
            filename=filename,
            original_path=original_path,
            thumbnail_path=thumbnail_path,
            file_extension=file_extension,
            file_size_bytes=file_size_bytes,
            category=category,
            page_count=page_count,
            ocr_engine=ocr_engine,
            recognition_mode=recognition_mode,
            language=language,
            preprocessing_preset=preprocessing_preset,
            preprocessing_options_json=json.dumps(preprocessing_options or {}),
            status=status,
            uploaded_at=uploaded_at or utc_now(),
        )
        session.add(doc)
        session.commit()
        session.refresh(doc)
        return doc


def add_document_page(
    document_id: int,
    page_number: int,
    original_image_path: str,
    processed_image_path: Optional[str] = None,
    status: str = "Waiting",
    db_path: Optional[Path] = None,
) -> DocumentPage:
    """Insert a page record for a document."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        page = DocumentPage(
            document_id=document_id,
            page_number=page_number,
            original_image_path=original_image_path,
            processed_image_path=processed_image_path,
            status=status,
        )
        session.add(page)
        session.commit()
        session.refresh(page)
        return page


def get_document(document_id: int, db_path: Optional[Path] = None) -> Optional[Document]:
    """Fetch a document with its pages and correction history eagerly loaded."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            return None
        _ = list(doc.pages)
        _ = list(doc.corrections)
        session.expunge(doc)
        return doc


def get_document_pages(document_id: int, db_path: Optional[Path] = None) -> list[DocumentPage]:
    """Return ordered pages for a document."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        pages = (
            session.query(DocumentPage)
            .filter(DocumentPage.document_id == document_id)
            .order_by(DocumentPage.page_number.asc())
            .all()
        )
        for p in pages:
            session.expunge(p)
        return pages


def update_document(
    document_id: int,
    db_path: Optional[Path] = None,
    **fields: Any,
) -> Optional[Document]:
    """Update fields on an existing document."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            return None
        for key, value in fields.items():
            if hasattr(doc, key):
                setattr(doc, key, value)
        doc.updated_at = utc_now()
        session.commit()
        session.refresh(doc)
        return doc


def update_document_page(
    page_id: int,
    db_path: Optional[Path] = None,
    **fields: Any,
) -> Optional[DocumentPage]:
    """Update fields on a document page."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        page = session.get(DocumentPage, page_id)
        if page is None:
            return None
        for key, value in fields.items():
            if hasattr(page, key):
                setattr(page, key, value)
        session.commit()
        session.refresh(page)
        return page


def save_page_correction(
    document_id: int,
    page_number: int,
    updated_text: str,
    editor_name: str = "User",
    db_path: Optional[Path] = None,
) -> tuple[bool, str]:
    """Persist a page transcription correction and record correction history."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            return False, "Document not found."
        page = (
            session.query(DocumentPage)
            .filter(
                DocumentPage.document_id == document_id,
                DocumentPage.page_number == page_number,
            )
            .first()
        )
        if page is None:
            return False, f"Page {page_number} not found."

        previous_text = page.corrected_text if page.corrected_text else page.ai_text
        if previous_text == updated_text:
            return False, "No changes detected in transcription text."

        page.corrected_text = updated_text
        history = CorrectionHistory(
            document_id=document_id,
            page_number=page_number,
            previous_text=previous_text,
            updated_text=updated_text,
            editor_name=editor_name,
            created_at=utc_now(),
        )
        session.add(history)

        all_pages = (
            session.query(DocumentPage)
            .filter(DocumentPage.document_id == document_id)
            .order_by(DocumentPage.page_number.asc())
            .all()
        )
        combined_corrected = "\n\n".join(
            (p.corrected_text if p.corrected_text else p.ai_text) for p in all_pages
        ).strip()
        doc.corrected_text = combined_corrected
        doc.is_corrected = True
        doc.updated_at = utc_now()
        session.commit()
        return True, "Correction saved."


def get_correction_history(
    document_id: int,
    page_number: Optional[int] = None,
    db_path: Optional[Path] = None,
) -> list[CorrectionHistory]:
    """Fetch correction history entries for a document."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        query = session.query(CorrectionHistory).filter(
            CorrectionHistory.document_id == document_id
        )
        if page_number is not None:
            query = query.filter(CorrectionHistory.page_number == page_number)
        rows = query.order_by(CorrectionHistory.created_at.desc()).all()
        for r in rows:
            session.expunge(r)
        return rows


def list_documents(
    search_query: str = "",
    category: str = "All",
    status: str = "All",
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    sort_by: str = "Newest First",
    limit: Optional[int] = None,
    offset: int = 0,
    db_path: Optional[Path] = None,
) -> tuple[list[Document], int]:
    """Query documents with search, filters, sorting, and pagination."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        query = session.query(Document)

        if search_query and search_query.strip():
            pattern = f"%{search_query.strip()}%"
            query = query.filter(
                or_(
                    Document.filename.ilike(pattern),
                    Document.category.ilike(pattern),
                    Document.ai_text.ilike(pattern),
                    Document.corrected_text.ilike(pattern),
                    Document.extracted_fields_json.ilike(pattern),
                )
            )

        if category and category != "All":
            query = query.filter(Document.category == category)

        if status and status != "All":
            query = query.filter(Document.status == status)

        if start_date is not None:
            query = query.filter(Document.uploaded_at >= start_date)

        if end_date is not None:
            end_inclusive = end_date + timedelta(days=1)
            query = query.filter(Document.uploaded_at < end_inclusive)

        total_count = query.count()

        sort_map = {
            "Newest First": Document.uploaded_at.desc(),
            "Oldest First": Document.uploaded_at.asc(),
            "Name (A-Z)": Document.filename.asc(),
            "Name (Z-A)": Document.filename.desc(),
            "Pages (High-Low)": Document.page_count.desc(),
            "Status": Document.status.asc(),
        }
        order_expr = sort_map.get(sort_by, Document.uploaded_at.desc())
        query = query.order_by(order_expr, Document.id.desc())

        if offset:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)

        rows = query.all()
        for doc in rows:
            session.expunge(doc)
        return rows, total_count


def delete_document(document_id: int, db_path: Optional[Path] = None) -> Optional[dict[str, Any]]:
    """Delete a document record and return file paths for cleanup."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            return None
        paths_to_remove: list[str] = [doc.original_path]
        if doc.thumbnail_path:
            paths_to_remove.append(doc.thumbnail_path)
        for p in doc.pages:
            if p.original_image_path:
                paths_to_remove.append(p.original_image_path)
            if p.processed_image_path:
                paths_to_remove.append(p.processed_image_path)
        filename = doc.filename
        session.delete(doc)
        session.commit()
        return {"filename": filename, "paths": paths_to_remove}


def create_batch_item(
    batch_id: str,
    filename: str,
    page_count: int = 1,
    document_id: Optional[int] = None,
    status: str = "Queued",
    db_path: Optional[Path] = None,
) -> BatchJobItem:
    """Create a batch job queue item."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        item = BatchJobItem(
            batch_id=batch_id,
            document_id=document_id,
            filename=filename,
            page_count=page_count,
            status=status,
        )
        session.add(item)
        session.commit()
        session.refresh(item)
        return item


def update_batch_item(
    item_id: int,
    db_path: Optional[Path] = None,
    **fields: Any,
) -> Optional[BatchJobItem]:
    """Update a batch job queue item."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        item = session.get(BatchJobItem, item_id)
        if item is None:
            return None
        for k, v in fields.items():
            if hasattr(item, k):
                setattr(item, k, v)
        session.commit()
        session.refresh(item)
        return item


def list_batch_items(batch_id: Optional[str] = None, db_path: Optional[Path] = None) -> list[BatchJobItem]:
    """List batch items, optionally filtered by batch_id."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        query = session.query(BatchJobItem)
        if batch_id:
            query = query.filter(BatchJobItem.batch_id == batch_id)
        rows = query.order_by(BatchJobItem.id.desc()).all()
        for r in rows:
            session.expunge(r)
        return rows


def delete_batch_item(item_id: int, db_path: Optional[Path] = None) -> bool:
    """Remove a batch job item from queue."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        item = session.get(BatchJobItem, item_id)
        if item is None:
            return False
        session.delete(item)
        session.commit()
        return True


def add_notification(
    title: str,
    message: str,
    level: str = "info",
    document_id: Optional[int] = None,
    db_path: Optional[Path] = None,
) -> Notification:
    """Insert a real application notification."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        notif = Notification(
            title=title,
            message=message,
            level=level,
            document_id=document_id,
            created_at=utc_now(),
        )
        session.add(notif)
        session.commit()
        session.refresh(notif)
        return notif


def list_notifications(limit: int = 15, db_path: Optional[Path] = None) -> list[Notification]:
    """Return latest notifications."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        rows = (
            session.query(Notification)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
            .limit(limit)
            .all()
        )
        for r in rows:
            session.expunge(r)
        return rows


def count_unread_notifications(db_path: Optional[Path] = None) -> int:
    """Return unread notification count."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        return session.query(func.count(Notification.id)).filter(Notification.is_read.is_(False)).scalar() or 0


def mark_all_notifications_read(db_path: Optional[Path] = None) -> None:
    """Mark all notifications as read."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        session.query(Notification).filter(Notification.is_read.is_(False)).update({"is_read": True})
        session.commit()


def get_all_settings(db_path: Optional[Path] = None) -> dict[str, str]:
    """Load persisted settings merged with defaults."""
    SessionLocal = get_session_factory(db_path)
    settings = dict(DEFAULT_APP_SETTINGS)
    with SessionLocal() as session:
        rows = session.query(AppSetting).all()
        for row in rows:
            settings[row.key] = row.value
    return settings


def save_settings(updates: dict[str, str], db_path: Optional[Path] = None) -> dict[str, str]:
    """Persist multiple setting key-value pairs."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        for key, value in updates.items():
            existing = session.get(AppSetting, key)
            if existing is None:
                session.add(AppSetting(key=key, value=str(value)))
            else:
                existing.value = str(value)
                existing.updated_at = utc_now()
        session.commit()
    return get_all_settings(db_path)


def clear_processing_history(db_path: Optional[Path] = None) -> dict[str, int]:
    """Clear batch jobs, notifications, and correction logs while keeping documents."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        corr_count = session.query(CorrectionHistory).delete()
        batch_count = session.query(BatchJobItem).delete()
        notif_count = session.query(Notification).delete()
        session.commit()
        return {
            "corrections_cleared": corr_count,
            "batch_items_cleared": batch_count,
            "notifications_cleared": notif_count,
        }


def delete_all_documents(db_path: Optional[Path] = None) -> list[str]:
    """Delete all document rows and return all stored file paths for cleanup."""
    SessionLocal = get_session_factory(db_path)
    with SessionLocal() as session:
        docs = session.query(Document).all()
        paths: list[str] = []
        for doc in docs:
            paths.append(doc.original_path)
            if doc.thumbnail_path:
                paths.append(doc.thumbnail_path)
            for page in doc.pages:
                if page.original_image_path:
                    paths.append(page.original_image_path)
                if page.processed_image_path:
                    paths.append(page.processed_image_path)
        session.query(CorrectionHistory).delete()
        session.query(DocumentPage).delete()
        session.query(Document).delete()
        session.query(BatchJobItem).delete()
        session.commit()
        return paths

"""Batch processing service for multi-document ingestion and OCR execution."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Optional

from database.models import BatchJobItem, utc_now
from database.repository import (
    add_notification,
    create_batch_item,
    delete_batch_item,
    get_document,
    list_batch_items,
    update_batch_item,
)
from services.document_service import ingest_uploaded_document, process_document_ocr


def enqueue_and_run_batch(
    files: list[tuple[str, bytes]],
    category: str = "General",
    ocr_engine: str = "Auto (TrOCR Handwriting + Tesseract Printed)",
    recognition_mode: str = "Handwriting Recognition",
    language: str = "eng",
    preprocessing_preset: str = "Handwritten Notes",
    preprocessing_options: Optional[dict[str, Any]] = None,
    progress_callback=None,
    db_path: Optional[Path] = None,
) -> tuple[str, list[BatchJobItem]]:
    """Ingest and sequentially process a batch of uploaded documents."""
    batch_id = f"batch_{uuid.uuid4().hex[:8]}"
    created_items: list[BatchJobItem] = []

    for filename, file_bytes in files:
        try:
            doc = ingest_uploaded_document(
                filename=filename,
                file_bytes=file_bytes,
                category=category,
                ocr_engine=ocr_engine,
                recognition_mode=recognition_mode,
                language=language,
                preprocessing_preset=preprocessing_preset,
                preprocessing_options=preprocessing_options,
                db_path=db_path,
            )
            item = create_batch_item(
                batch_id=batch_id,
                filename=doc.filename,
                page_count=doc.page_count,
                document_id=doc.id,
                status="Queued",
                db_path=db_path,
            )
        except Exception as exc:
            item = create_batch_item(
                batch_id=batch_id,
                filename=filename,
                page_count=0,
                document_id=None,
                status="Failed",
                db_path=db_path,
            )
            update_batch_item(
                item.id,
                db_path=db_path,
                warning_or_error=str(exc),
                completed_at=utc_now(),
            )
        created_items.append(item)

    total = len(created_items)
    for idx, item in enumerate(created_items, start=1):
        if item.document_id is None:
            continue
        update_batch_item(item.id, db_path=db_path, status="Processing")
        if progress_callback:
            progress_callback(idx, total, item.filename)
        try:
            doc = process_document_ocr(
                item.document_id,
                ocr_engine=ocr_engine,
                recognition_mode=recognition_mode,
                language=language,
                preprocessing_preset=preprocessing_preset,
                preprocessing_options=preprocessing_options,
                db_path=db_path,
            )
            update_batch_item(
                item.id,
                db_path=db_path,
                status=doc.status,
                duration_sec=doc.processing_time_sec,
                warning_or_error=doc.error_message,
                completed_at=utc_now(),
            )
        except Exception as exc:
            failed_doc = get_document(item.document_id, db_path=db_path)
            update_batch_item(
                item.id,
                db_path=db_path,
                status="Failed",
                duration_sec=failed_doc.processing_time_sec if failed_doc else None,
                warning_or_error=str(exc),
                completed_at=utc_now(),
            )

    items = list_batch_items(batch_id=batch_id, db_path=db_path)
    completed_ok = sum(1 for i in items if i.status in ("Completed", "Completed with warnings"))
    failed_cnt = sum(1 for i in items if i.status == "Failed")
    add_notification(
        title="Batch Run Finished",
        message=f"Batch {batch_id}: {completed_ok}/{total} succeeded, {failed_cnt} failed.",
        level="success" if failed_cnt == 0 else "warning",
        db_path=db_path,
    )
    return batch_id, items


def retry_batch_item(item_id: int, db_path: Optional[Path] = None) -> Optional[BatchJobItem]:
    """Retry OCR processing on a failed or warning batch item."""
    items = [i for i in list_batch_items(db_path=db_path) if i.id == item_id]
    if not items:
        return None
    item = items[0]
    if item.document_id is None:
        return item

    update_batch_item(item.id, db_path=db_path, status="Processing", warning_or_error=None)
    try:
        doc = process_document_ocr(item.document_id, db_path=db_path)
        return update_batch_item(
            item.id,
            db_path=db_path,
            status=doc.status,
            duration_sec=doc.processing_time_sec,
            warning_or_error=doc.error_message,
            completed_at=utc_now(),
        )
    except Exception as exc:
        return update_batch_item(
            item.id,
            db_path=db_path,
            status="Failed",
            warning_or_error=str(exc),
            completed_at=utc_now(),
        )


def remove_batch_item(item_id: int, db_path: Optional[Path] = None) -> bool:
    """Remove a batch item from the queue table."""
    return delete_batch_item(item_id, db_path=db_path)

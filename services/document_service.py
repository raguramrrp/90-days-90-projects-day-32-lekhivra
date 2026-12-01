"""Core document ingestion, OCR execution, reprocessing, and export services."""

from __future__ import annotations

import csv
import io
import json
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Optional

from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from config.settings import (
    DEFAULT_MAX_UPLOAD_MB,
    PREPROCESSING_PRESETS,
    PROCESSED_DIR,
    ensure_storage_dirs,
)
from database.models import Document, utc_now
from database.repository import (
    add_document_page,
    add_notification,
    create_document,
    delete_document as repo_delete_document,
    get_all_settings,
    get_document,
    get_document_pages,
    update_document,
    update_document_page,
)
from ocr.document_loader import (
    create_thumbnail,
    extract_document_pages,
    save_uploaded_bytes,
    validate_uploaded_file,
)
from ocr.engine import ENGINE_AUTO, recognize_page_image
from ocr.field_extractor import extract_structured_fields
from ocr.preprocessing import (
    crop_image_percent,
    preprocess_for_handwriting_trocr,
    preprocess_image,
    rotate_image,
)


def resolve_preprocessing_options(
    preset_name: str,
    overrides: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Merge a named preprocessing preset with optional user overrides."""
    base = dict(PREPROCESSING_PRESETS.get(preset_name, PREPROCESSING_PRESETS["Handwritten Notes"]))
    if overrides:
        base.update(overrides)
    return base


def ingest_uploaded_document(
    filename: str,
    file_bytes: bytes,
    category: str = "General",
    ocr_engine: str = ENGINE_AUTO,
    recognition_mode: str = "Handwriting Recognition",
    language: str = "eng",
    preprocessing_preset: str = "Handwritten Notes",
    preprocessing_options: Optional[dict[str, Any]] = None,
    uploaded_at=None,
    db_path: Optional[Path] = None,
) -> Document:
    """Validate, store, rasterize pages, create thumbnail, and register document in DB."""
    ensure_storage_dirs()
    settings = get_all_settings(db_path)
    max_mb = int(settings.get("max_upload_mb", str(DEFAULT_MAX_UPLOAD_MB)))

    ok, err = validate_uploaded_file(filename, len(file_bytes), max_mb)
    if not ok:
        raise ValueError(err)

    saved_path = save_uploaded_bytes(filename, file_bytes)
    doc_uid = uuid.uuid4().hex[:12]
    page_paths = extract_document_pages(saved_path, doc_uid=doc_uid)

    with Image.open(page_paths[0]) as first_img:
        thumb_path = create_thumbnail(first_img, doc_uid=doc_uid)

    ext = Path(filename).suffix.lower().lstrip(".")
    resolved_opts = resolve_preprocessing_options(preprocessing_preset, preprocessing_options)

    doc = create_document(
        filename=Path(filename).name,
        original_path=str(saved_path),
        file_extension=ext,
        file_size_bytes=len(file_bytes),
        category=category,
        page_count=len(page_paths),
        thumbnail_path=str(thumb_path),
        ocr_engine=ocr_engine,
        recognition_mode=recognition_mode,
        language=language,
        preprocessing_preset=preprocessing_preset,
        preprocessing_options=resolved_opts,
        status="Waiting",
        uploaded_at=uploaded_at,
        db_path=db_path,
    )

    for idx, page_path in enumerate(page_paths, start=1):
        add_document_page(
            document_id=doc.id,
            page_number=idx,
            original_image_path=str(page_path),
            status="Waiting",
            db_path=db_path,
        )

    add_notification(
        title="Document Uploaded",
        message=f"'{doc.filename}' ({doc.page_count} page{'s' if doc.page_count != 1 else ''}) added to workspace.",
        level="info",
        document_id=doc.id,
        db_path=db_path,
    )
    return get_document(doc.id, db_path=db_path) or doc


def process_document_ocr(
    document_id: int,
    ocr_engine: Optional[str] = None,
    recognition_mode: Optional[str] = None,
    language: Optional[str] = None,
    preprocessing_preset: Optional[str] = None,
    preprocessing_options: Optional[dict[str, Any]] = None,
    page_transforms: Optional[dict[int, dict[str, Any]]] = None,
    processed_at=None,
    progress_callback=None,
    db_path: Optional[Path] = None,
) -> Document:
    """
    Execute preprocessing and OCR across all pages of a document.

    page_transforms can specify per-page {rotation_deg, crop_box: (l, t, r, b)}.
    """
    ensure_storage_dirs()
    doc = get_document(document_id, db_path=db_path)
    if doc is None:
        raise ValueError(f"Document #{document_id} not found.")

    engine = ocr_engine or doc.ocr_engine or ENGINE_AUTO
    mode = recognition_mode or doc.recognition_mode
    lang = language or doc.language
    preset = preprocessing_preset or doc.preprocessing_preset
    opts = resolve_preprocessing_options(
        preset,
        preprocessing_options if preprocessing_options is not None else json.loads(doc.preprocessing_options_json or "{}"),
    )

    update_document(
        document_id,
        db_path=db_path,
        status="Processing",
        ocr_engine=engine,
        recognition_mode=mode,
        language=lang,
        preprocessing_preset=preset,
        preprocessing_options_json=json.dumps(opts),
        error_message=None,
    )

    pages = get_document_pages(document_id, db_path=db_path)
    if not pages:
        update_document(document_id, db_path=db_path, status="Failed", error_message="No pages found.")
        raise RuntimeError("Document has no pages to process.")

    doc_proc_dir = PROCESSED_DIR / f"doc_{document_id}"
    doc_proc_dir.mkdir(parents=True, exist_ok=True)

    started_total = time.perf_counter()
    page_texts: list[str] = []
    warnings: list[str] = []
    total_pages = len(pages)
    any_orientation_updated = False

    try:
        for page_idx, page in enumerate(pages, start=1):
            update_document_page(page.id, db_path=db_path, status="Processing", error_message=None)
            img_path = Path(page.original_image_path)
            if not img_path.exists():
                raise FileNotFoundError(f"Missing page image: {img_path}")

            with Image.open(img_path) as raw_img:
                working = raw_img.convert("RGB")
                transforms = (page_transforms or {}).get(page.page_number, {})
                rotation = int(transforms.get("rotation_deg", 0))
                if rotation % 360 != 0:
                    working = rotate_image(working, rotation)
                crop_box = transforms.get("crop_box")
                if crop_box and tuple(crop_box) != (0, 0, 100, 100):
                    working = crop_image_percent(working, *crop_box)

                processed_img, _meta = preprocess_image(working, opts)
                trocr_img = preprocess_for_handwriting_trocr(working, opts)
                proc_path = doc_proc_dir / f"page_{page.page_number:03d}_proc.png"
                processed_img.save(proc_path, format="PNG")

                def _line_cb(done_l: int, total_l: int, _p=page_idx) -> None:
                    if progress_callback:
                        progress_callback(_p, total_pages, done_l, total_l)

                ocr_res = recognize_page_image(
                    processed_img,
                    recognition_mode=mode,
                    language=lang,
                    ocr_engine=engine,
                    trocr_image=trocr_img,
                    auto_orient=(rotation % 360 == 0),
                    progress_callback=_line_cb,
                )

                # If user manually rotated the page OR auto-orient detected sideways handwriting,
                # persist upright page/processed/thumbnail images so Viewer & OCR stay aligned.
                effective_extra_rot = ocr_res.applied_rotation_deg
                if rotation % 360 != 0 or effective_extra_rot != 0:
                    any_orientation_updated = True
                    if effective_extra_rot != 0:
                        working = rotate_image(working, effective_extra_rot)
                        processed_img, _meta = preprocess_image(working, opts)
                    # Persist rotated original only when no custom crop altered dimensions
                    if not (crop_box and tuple(crop_box) != (0, 0, 100, 100)):
                        working.save(img_path, format="PNG")
                        if page.page_number == 1 and doc.thumbnail_path:
                            create_thumbnail(working, doc_uid=Path(img_path).parent.name)
                    processed_img.save(proc_path, format="PNG")

            if ocr_res.warning:
                warnings.append(f"Page {page.page_number}: {ocr_res.warning}")

            update_document_page(
                page.id,
                db_path=db_path,
                processed_image_path=str(proc_path),
                ai_text=ocr_res.text,
                corrected_text=ocr_res.text if (not page.corrected_text or rotation % 360 != 0 or effective_extra_rot != 0) else page.corrected_text,
                processing_time_sec=ocr_res.duration_sec,
                status="Completed" if not ocr_res.warning else "Completed with warnings",
                error_message=ocr_res.warning,
            )
            page_texts.append(ocr_res.text)

        total_elapsed = round(time.perf_counter() - started_total, 3)
        combined_ai_text = "\n\n".join(t for t in page_texts if t).strip()
        fields = extract_structured_fields(combined_ai_text)
        final_status = "Completed" if not warnings else "Completed with warnings"

        updated = update_document(
            document_id,
            db_path=db_path,
            status=final_status,
            error_message="; ".join(warnings) if warnings else None,
            processing_time_sec=total_elapsed,
            ai_text=combined_ai_text,
            corrected_text=combined_ai_text if (not doc.is_corrected or any_orientation_updated) else doc.corrected_text,
            is_corrected=False if any_orientation_updated else doc.is_corrected,
            extracted_fields_json=json.dumps(fields),
            processed_at=processed_at or utc_now(),
        )

        add_notification(
            title="Recognition Completed" if final_status == "Completed" else "Completed with Warnings",
            message=f"'{doc.filename}' processed in {total_elapsed:.2f}s ({len(pages)} page{'s' if len(pages) != 1 else ''}).",
            level="success" if final_status == "Completed" else "warning",
            document_id=document_id,
            db_path=db_path,
        )
        return updated or get_document(document_id, db_path=db_path)

    except Exception as exc:
        total_elapsed = round(time.perf_counter() - started_total, 3)
        update_document(
            document_id,
            db_path=db_path,
            status="Failed",
            error_message=str(exc),
            processing_time_sec=total_elapsed,
        )
        add_notification(
            title="Recognition Failed",
            message=f"'{doc.filename}' failed: {exc}",
            level="error",
            document_id=document_id,
            db_path=db_path,
        )
        raise


def remove_document_and_files(document_id: int, db_path: Optional[Path] = None) -> bool:
    """Delete a document from DB and remove associated stored files."""
    deleted = repo_delete_document(document_id, db_path=db_path)
    if not deleted:
        return False

    for path_str in deleted.get("paths", []):
        if path_str:
            p = Path(path_str)
            try:
                if p.exists() and p.is_file():
                    p.unlink()
            except OSError:
                pass

    doc_proc_dir = PROCESSED_DIR / f"doc_{document_id}"
    if doc_proc_dir.exists():
        shutil.rmtree(doc_proc_dir, ignore_errors=True)

    add_notification(
        title="Document Deleted",
        message=f"Removed '{deleted['filename']}' and its stored files.",
        level="info",
        db_path=db_path,
    )
    return True


def build_document_export(
    document: Document,
    export_format: str = "TXT",
    include_original: bool = True,
    include_corrected: bool = True,
    include_fields: bool = True,
) -> tuple[bytes, str, str]:
    """
    Generate downloadable export bytes, filename, and MIME type.
    Supports TXT, JSON, CSV, MD, and PDF.
    """
    fmt = export_format.upper()
    stem = Path(document.filename).stem
    fields = json.loads(document.extracted_fields_json or "{}")
    if not fields:
        fields = extract_structured_fields(document.corrected_text or document.ai_text)

    if fmt == "JSON":
        payload: dict[str, Any] = {
            "document_id": document.id,
            "filename": document.filename,
            "category": document.category,
            "status": document.status,
            "page_count": document.page_count,
            "recognition_mode": document.recognition_mode,
            "language": document.language,
            "processing_time_sec": document.processing_time_sec,
            "processed_at": document.processed_at.isoformat() if document.processed_at else None,
        }
        if include_fields:
            payload["extracted_fields"] = fields
        if include_original:
            payload["original_ai_text"] = document.ai_text
        if include_corrected:
            payload["corrected_text"] = document.corrected_text or document.ai_text
        return (
            json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8"),
            f"{stem}_lekhivra.json",
            "application/json",
        )

    if fmt == "CSV":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Field", "Value"])
        writer.writerow(["Filename", document.filename])
        writer.writerow(["Category", document.category])
        writer.writerow(["Status", document.status])
        writer.writerow(["Pages", document.page_count])
        if include_fields:
            for k, v in fields.items():
                writer.writerow([f"Extracted: {k}", v])
        if include_original:
            writer.writerow(["Original AI Text", document.ai_text])
        if include_corrected:
            writer.writerow(["Corrected Text", document.corrected_text or document.ai_text])
        return (
            buf.getvalue().encode("utf-8-sig"),
            f"{stem}_lekhivra.csv",
            "text/csv",
        )

    if fmt == "MD":
        lines = [
            f"# {document.filename}",
            "",
            f"- **Category:** {document.category}",
            f"- **Status:** {document.status}",
            f"- **Pages:** {document.page_count}",
            f"- **Mode:** {document.recognition_mode}",
            "",
        ]
        if include_fields:
            lines.extend(["## Extracted Fields", "", "| Field | Value |", "|---|---|"])
            for k, v in fields.items():
                lines.append(f"| {k} | {v} |")
            lines.append("")
        if include_corrected:
            lines.extend(["## Corrected Transcription", "", document.corrected_text or document.ai_text or "(Empty)", ""])
        if include_original:
            lines.extend(["## Original AI Output", "", document.ai_text or "(Empty)", ""])
        return (
            "\n".join(lines).encode("utf-8"),
            f"{stem}_lekhivra.md",
            "text/markdown",
        )

    if fmt == "PDF":
        pdf_buf = io.BytesIO()
        c = canvas.Canvas(pdf_buf, pagesize=letter)
        width, height = letter
        y = height - 50

        def write_line(text_line: str, font: str = "Helvetica", size: int = 10, step: int = 14) -> None:
            nonlocal y
            if y < 55:
                c.showPage()
                y = height - 50
            c.setFont(font, size)
            c.drawString(50, y, text_line[:95])
            y -= step

        write_line(f"LEKHIVRA Transcription Export: {document.filename}", "Helvetica-Bold", 14, 22)
        write_line(f"Category: {document.category} | Status: {document.status} | Pages: {document.page_count}", "Helvetica", 9, 18)

        if include_fields:
            write_line("Extracted Fields", "Helvetica-Bold", 11, 16)
            for k, v in fields.items():
                write_line(f"  {k}: {v}", "Helvetica", 10, 14)
            y -= 6

        if include_corrected:
            write_line("Corrected Transcription", "Helvetica-Bold", 11, 16)
            for raw_line in (document.corrected_text or document.ai_text or "(Empty)").splitlines():
                write_line(raw_line, "Helvetica", 10, 14)
            y -= 8

        if include_original:
            write_line("Original AI Output", "Helvetica-Bold", 11, 16)
            for raw_line in (document.ai_text or "(Empty)").splitlines():
                write_line(raw_line, "Helvetica", 10, 14)

        c.save()
        return (
            pdf_buf.getvalue(),
            f"{stem}_lekhivra.pdf",
            "application/pdf",
        )

    # Default TXT
    sections = [
        f"LEKHIVRA Transcription Export",
        f"Document: {document.filename}",
        f"Category: {document.category} | Status: {document.status} | Pages: {document.page_count}",
        "=" * 60,
    ]
    if include_fields:
        sections.append("EXTRACTED FIELDS:")
        for k, v in fields.items():
            sections.append(f"  {k}: {v}")
        sections.append("")
    if include_corrected:
        sections.append("CORRECTED TRANSCRIPTION:")
        sections.append(document.corrected_text or document.ai_text or "(Empty)")
        sections.append("")
    if include_original:
        sections.append("ORIGINAL AI OUTPUT:")
        sections.append(document.ai_text or "(Empty)")
    return (
        "\n".join(sections).encode("utf-8"),
        f"{stem}_lekhivra.txt",
        "text/plain",
    )

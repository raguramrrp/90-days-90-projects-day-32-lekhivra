"""End-to-end tests for validation, PDF/image ingestion, and local Tesseract OCR."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from database.models import init_db
from ocr.document_loader import validate_uploaded_file
from ocr.engine import ENGINE_AUTO, ENGINE_TESSERACT, get_engine_diagnostics, get_language_options
from ocr.line_segmenter import segment_handwritten_lines
from services.document_service import ingest_uploaded_document, process_document_ocr, remove_document_and_files
from services.sample_data import _render_notebook_page, _render_sample_pdf


def test_file_validation_rejects_invalid_inputs() -> None:
    ok, msg = validate_uploaded_file("malware.exe", 500, 20)
    assert ok is False
    assert "Unsupported format" in msg

    ok_empty, msg_empty = validate_uploaded_file("note.png", 0, 20)
    assert ok_empty is False
    assert "empty" in msg_empty.lower()

    ok_big, msg_big = validate_uploaded_file("big.pdf", 25 * 1024 * 1024, 20)
    assert ok_big is False
    assert "exceeds" in msg_big.lower()


def test_end_to_end_image_and_pdf_ocr(tmp_path: Path) -> None:
    diag = get_engine_diagnostics()
    if not diag["available"]:
        pytest.skip("Tesseract OCR binary not installed on host.")

    langs = get_language_options()
    assert "eng" in langs

    db_file = tmp_path / "e2e.db"
    init_db(db_file)

    img_path = tmp_path / "note.png"
    _render_notebook_page(
        [
            "Author: Ananya Krishnan",
            "Date: 18/11/2026",
            "Email: ananya.k@university.edu",
            "Phone: +91 98401 22410",
            "Handwritten OCR pipeline test.",
        ],
        img_path,
    )

    doc = ingest_uploaded_document(
        filename="note.png",
        file_bytes=img_path.read_bytes(),
        category="Academic Notes",
        ocr_engine=ENGINE_TESSERACT,
        db_path=db_file,
    )
    assert doc.page_count == 1
    assert doc.status == "Waiting"

    processed = process_document_ocr(doc.id, ocr_engine=ENGINE_TESSERACT, db_path=db_file)
    assert processed.status in ("Completed", "Completed with warnings")
    assert processed.processing_time_sec is not None and processed.processing_time_sec > 0
    assert "ananya" in processed.ai_text.lower() or "ocr" in processed.ai_text.lower()
    fields = json.loads(processed.extracted_fields_json)
    assert "Email" in fields

    # Verify OpenCV line segmentation on cursive handwriting sample
    cursive_path = tmp_path / "cursive_note.png"
    _render_notebook_page(
        [
            "Meeting Notes",
            "Prepared By: Meera Nair",
            "Email: meera.nair@lekhivra.io",
        ],
        cursive_path,
        cursive=True,
    )
    from PIL import Image

    with Image.open(cursive_path) as c_img:
        seg_lines = segment_handwritten_lines(c_img)
    assert len(seg_lines) >= 2

    if diag.get("trocr_available") and diag.get("trocr_cached"):
        hw_doc = ingest_uploaded_document(
            filename="cursive_note.png",
            file_bytes=cursive_path.read_bytes(),
            category="Meeting Notes",
            ocr_engine=ENGINE_AUTO,
            recognition_mode="Handwriting Recognition",
            db_path=db_file,
        )
        hw_proc = process_document_ocr(hw_doc.id, ocr_engine=ENGINE_AUTO, db_path=db_file)
        assert hw_proc.status in ("Completed", "Completed with warnings")
        assert len(hw_proc.ai_text.strip()) > 0
        remove_document_and_files(hw_doc.id, db_path=db_file)

    # Multi-page PDF ingestion & OCR
    pdf_path = tmp_path / "report.pdf"
    _render_sample_pdf(
        [
            "QUARTERLY REPORT",
            "Prepared By: Vikramaditya Rao",
            "Date: 2026-11-30",
            "Email: vikram@civicarchive.org",
        ],
        pdf_path,
    )
    pdf_doc = ingest_uploaded_document(
        filename="report.pdf",
        file_bytes=pdf_path.read_bytes(),
        category="Reports",
        recognition_mode="Printed Text OCR",
        preprocessing_preset="Printed Document",
        db_path=db_file,
    )
    assert pdf_doc.page_count == 2

    pdf_proc = process_document_ocr(pdf_doc.id, db_path=db_file)
    assert pdf_proc.status == "Completed"
    assert "REPORT" in pdf_proc.ai_text.upper()
    assert "PAGE 2" in pdf_proc.ai_text.upper()

    assert remove_document_and_files(doc.id, db_path=db_file) is True
    assert remove_document_and_files(pdf_doc.id, db_path=db_file) is True

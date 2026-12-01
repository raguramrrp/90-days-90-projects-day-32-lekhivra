"""Tests for exports, batch processing queue, and database-backed analytics."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from database.models import init_db
from ocr.engine import ENGINE_TESSERACT, get_engine_diagnostics
from services.analytics_service import compute_dashboard_kpis, get_analytics_breakdowns, get_processing_trend_df
from services.batch_service import enqueue_and_run_batch, remove_batch_item, retry_batch_item
from services.document_service import build_document_export, ingest_uploaded_document, process_document_ocr, remove_document_and_files
from tests.helpers import render_test_pdf


def test_exports_all_formats(tmp_path: Path) -> None:
    diag = get_engine_diagnostics()
    if not diag["available"]:
        pytest.skip("Tesseract OCR binary not installed on host.")

    db_file = tmp_path / "exp.db"
    init_db(db_file)

    pdf_path = tmp_path / "doc.pdf"
    render_test_pdf(["LEKHIVRA EXPORT TEST", "Name: Meera Nair", "Email: meera@lekhivra.io"], pdf_path)
    doc = ingest_uploaded_document("doc.pdf", pdf_path.read_bytes(), category="Letters", ocr_engine=ENGINE_TESSERACT, db_path=db_file)
    doc = process_document_ocr(doc.id, ocr_engine=ENGINE_TESSERACT, recognition_mode="Printed Text OCR", db_path=db_file)

    for fmt in ("TXT", "JSON", "CSV", "MD", "PDF"):
        content, fname, mime = build_document_export(doc, export_format=fmt)
        assert len(content) > 20
        assert fname.endswith(f".{fmt.lower()}")
        assert "/" in mime
        if fmt == "JSON":
            parsed = json.loads(content.decode("utf-8"))
            assert parsed["filename"] == "doc.pdf"

    remove_document_and_files(doc.id, db_path=db_file)


def test_batch_processing_and_analytics(tmp_path: Path) -> None:
    diag = get_engine_diagnostics()
    if not diag["available"]:
        pytest.skip("Tesseract OCR binary not installed on host.")

    db_file = tmp_path / "batch.db"
    init_db(db_file)

    # Empty state KPIs must be zero
    empty_kpis = compute_dashboard_kpis(db_path=db_file)
    assert empty_kpis["total_documents"] == 0
    assert empty_kpis["pages_processed"] == 0

    pdf1 = tmp_path / "b1.pdf"
    render_test_pdf(["BATCH FILE ONE", "Email: one@lekhivra.io"], pdf1)

    batch_id, items = enqueue_and_run_batch(
        files=[("b1.pdf", pdf1.read_bytes()), ("invalid.exe", b"bad")],
        category="Reports",
        ocr_engine=ENGINE_TESSERACT,
        recognition_mode="Printed Text OCR",
        preprocessing_preset="Printed Document",
        db_path=db_file,
    )
    assert batch_id.startswith("batch_")
    assert len(items) == 2
    statuses = {i.filename: i.status for i in items}
    assert statuses["b1.pdf"] == "Completed"
    assert statuses["invalid.exe"] == "Failed"

    # Retry completed item & remove failed item
    ok_item = next(i for i in items if i.filename == "b1.pdf")
    bad_item = next(i for i in items if i.filename == "invalid.exe")
    retried = retry_batch_item(ok_item.id, db_path=db_file)
    assert retried is not None
    assert remove_batch_item(bad_item.id, db_path=db_file) is True

    # Real analytics queries reflect processed batch
    kpis = compute_dashboard_kpis(db_path=db_file)
    assert kpis["total_documents"] == 1
    assert kpis["pages_processed"] == 2
    assert kpis["successful_jobs"] == 1

    trend = get_processing_trend_df(days=7, db_path=db_file)
    assert trend["processed"].sum() == 1

    breakdowns = get_analytics_breakdowns(days=30, db_path=db_file)
    assert not breakdowns["categories"].empty
    assert not breakdowns["statuses"].empty

    if ok_item.document_id:
        remove_document_and_files(ok_item.document_id, db_path=db_file)

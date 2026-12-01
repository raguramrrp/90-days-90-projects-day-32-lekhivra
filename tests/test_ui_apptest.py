"""Streamlit AppTest verification across all 7 LEKHIVRA pages and user-upload workflow."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from database.repository import list_documents
from ocr.engine import ENGINE_TESSERACT
from services.document_service import ingest_uploaded_document, process_document_ocr, remove_document_and_files
from tests.helpers import render_test_note_image


def test_app_clean_startup_and_all_pages(tmp_path: Path, monkeypatch) -> None:
    db_file = tmp_path / "ui_test.db"
    monkeypatch.setenv("LEKHIVRA_DB_PATH", str(db_file))

    import config.settings as cfg
    import database.models as db_models
    import views.settings as set_view

    monkeypatch.setattr(cfg, "DB_PATH", db_file)
    monkeypatch.setattr(db_models, "DB_PATH", db_file)
    monkeypatch.setattr(set_view, "DB_PATH", db_file)

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=60)
    at.run()
    assert not at.exception

    # Startup must be completely clean (0 preloaded documents)
    docs, total = list_documents(db_path=db_file)
    assert total == 0
    assert at.session_state["active_page"] == "Overview"

    # Navigate all 7 pages in empty state cleanly
    for nav_key in (
        "nav_workspace",
        "nav_transcription",
        "nav_archive",
        "nav_batch",
        "nav_analytics",
        "nav_settings",
        "nav_overview",
    ):
        btn = next(b for b in at.button if b.key == nav_key)
        btn.click()
        at.run()
        assert not at.exception, f"Exception rendered on empty {nav_key}: {at.exception}"

    # Simulate user uploading and recognizing a document
    note_img = tmp_path / "user_upload.png"
    render_test_note_image(["Author: Raguram", "Date: 02/12/2026", "Email: ragu@example.org"], note_img)
    doc = ingest_uploaded_document(
        filename="user_upload.png",
        file_bytes=note_img.read_bytes(),
        category="Academic Notes",
        ocr_engine=ENGINE_TESSERACT,
        db_path=db_file,
    )
    process_document_ocr(doc.id, ocr_engine=ENGINE_TESSERACT, db_path=db_file)

    # Navigate all 7 pages with active document data
    for nav_key in (
        "nav_overview",
        "nav_workspace",
        "nav_transcription",
        "nav_archive",
        "nav_batch",
        "nav_analytics",
        "nav_settings",
    ):
        btn = next(b for b in at.button if b.key == nav_key)
        btn.click()
        at.run()
        assert not at.exception, f"Exception rendered with data on {nav_key}: {at.exception}"

    # Test viewer Zoom, Rotate, and Transcription Reset to AI Output buttons without exceptions
    next(b for b in at.button if b.key == "nav_transcription").click()
    at.run()
    assert not at.exception
    next(b for b in at.button if b.key == f"tr_zin_{doc.id}").click()
    at.run()
    assert not at.exception
    next(b for b in at.button if b.key == f"tr_rotr_{doc.id}").click()
    at.run()
    assert not at.exception
    assert at.session_state[f"doc_rot_{doc.id}_1"] == 90
    next(b for b in at.button if b.key == f"tr_reset_ai_{doc.id}_1").click()
    at.run()
    assert not at.exception

    remove_document_and_files(doc.id, db_path=db_file)

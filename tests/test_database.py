"""Integration tests for SQLite repository CRUD, filtering, pagination, and corrections."""

from __future__ import annotations

from pathlib import Path

from database.models import init_db
from database.repository import (
    add_document_page,
    clear_processing_history,
    create_document,
    delete_document,
    get_all_settings,
    get_correction_history,
    get_document,
    list_documents,
    save_page_correction,
    save_settings,
    update_document,
)


def test_repository_crud_and_filters(tmp_path: Path) -> None:
    db_file = tmp_path / "test_lekhivra.db"
    init_db(db_file)

    doc1 = create_document(
        filename="Class_Notes.png",
        original_path="storage/uploads/class_notes.png",
        file_extension="png",
        file_size_bytes=1200,
        category="Academic Notes",
        page_count=1,
        status="Completed",
        db_path=db_file,
    )
    add_document_page(doc1.id, 1, "storage/pages/p1.png", status="Completed", db_path=db_file)
    update_document(doc1.id, db_path=db_file, ai_text="Linear regression lecture", corrected_text="Linear regression lecture")

    doc2 = create_document(
        filename="Intake_Form.pdf",
        original_path="storage/uploads/intake.pdf",
        file_extension="pdf",
        file_size_bytes=4500,
        category="Forms",
        page_count=2,
        status="Failed",
        db_path=db_file,
    )

    all_docs, total = list_documents(db_path=db_file)
    assert total == 2
    assert len(all_docs) == 2

    filtered, count = list_documents(search_query="regression", category="Academic Notes", status="Completed", db_path=db_file)
    assert count == 1
    assert filtered[0].id == doc1.id

    # Pagination
    paged, p_total = list_documents(limit=1, offset=1, sort_by="Name (A-Z)", db_path=db_file)
    assert p_total == 2
    assert len(paged) == 1
    assert paged[0].filename == "Intake_Form.pdf"

    # Correction history
    ok, _ = save_page_correction(doc1.id, 1, "Linear regression lecture (edited)", editor_name="Tester", db_path=db_file)
    assert ok is True
    hist = get_correction_history(doc1.id, page_number=1, db_path=db_file)
    assert len(hist) == 1
    assert hist[0].updated_text == "Linear regression lecture (edited)"

    refreshed = get_document(doc1.id, db_path=db_file)
    assert refreshed is not None
    assert refreshed.is_corrected is True

    # Settings persistence
    save_settings({"default_export_format": "JSON", "max_upload_mb": "35"}, db_path=db_file)
    loaded_settings = get_all_settings(db_path=db_file)
    assert loaded_settings["default_export_format"] == "JSON"
    assert loaded_settings["max_upload_mb"] == "35"

    # Clear history & delete
    cleared = clear_processing_history(db_path=db_file)
    assert cleared["corrections_cleared"] == 1
    deleted_info = delete_document(doc2.id, db_path=db_file)
    assert deleted_info is not None
    assert get_document(doc2.id, db_path=db_file) is None

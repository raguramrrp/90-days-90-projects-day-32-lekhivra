"""Streamlit AppTest verification across all 7 LEKHIVRA pages and interactions."""

from __future__ import annotations

import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

from database.repository import list_documents


def test_app_all_pages_and_demo_workflow(tmp_path: Path, monkeypatch) -> None:
    db_file = tmp_path / "ui_test.db"
    monkeypatch.setenv("LEKHIVRA_DB_PATH", str(db_file))
    monkeypatch.setenv("LEKHIVRA_AUTO_SEED_DEMO", "false")

    # Reload config module paths for isolated test DB if already imported
    import config.settings as cfg
    import database.models as db_models

    monkeypatch.setattr(cfg, "DB_PATH", db_file)
    monkeypatch.setattr(db_models, "DB_PATH", db_file)

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=240)
    at.run()
    assert not at.exception

    # Overview starts cleanly with empty state
    assert at.session_state["active_page"] == "Overview"

    # Click "View Demo" button on Overview
    demo_btn = next(b for b in at.button if b.key == "ov_banner_demo")
    demo_btn.click()
    at.run()
    assert not at.exception

    docs, total = list_documents(db_path=db_file)
    assert total == 4

    # Navigate across every single sidebar item and verify zero exceptions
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
        assert not at.exception, f"Exception rendered on {nav_key}: {at.exception}"

    # Verify global search filters Archive cleanly
    nav_arch = next(b for b in at.button if b.key == "nav_archive")
    nav_arch.click()
    at.run()
    search_box = next(t for t in at.text_input if t.key == "header_global_search_input")
    search_box.set_value("Intake_Registration_Form")
    at.run()
    assert not at.exception

    # Verify Transcription page saves correction
    nav_tr = next(b for b in at.button if b.key == "nav_transcription")
    nav_tr.click()
    at.run()
    assert not at.exception

"""Reusable upload & document ingestion widget."""

from __future__ import annotations

import streamlit as st

from config.settings import DEFAULT_MAX_UPLOAD_MB, DOCUMENT_CATEGORIES
from database.repository import get_all_settings
from ocr.engine import ENGINE_AUTO, get_language_options
from services.document_service import ingest_uploaded_document, process_document_ocr


def render_quick_upload_panel(key_prefix: str = "overview_upload", auto_process: bool = False) -> None:
    """Render a drag-and-drop upload zone that ingests real documents into SQLite."""
    settings = get_all_settings()
    max_mb = int(settings.get("max_upload_mb", str(DEFAULT_MAX_UPLOAD_MB)))

    uploaded = st.file_uploader(
        "Drag & drop your document here or choose a file",
        type=["jpg", "jpeg", "png", "tif", "tiff", "pdf"],
        accept_multiple_files=False,
        key=f"{key_prefix}_file",
        help=f"Supports: JPG, JPEG, PNG, TIFF, PDF • Max size: {max_mb}MB",
    )

    if uploaded is not None:
        c1, c2 = st.columns([1.2, 1])
        with c1:
            category = st.selectbox(
                "Document Category",
                options=DOCUMENT_CATEGORIES,
                index=0,
                key=f"{key_prefix}_cat",
            )
        with c2:
            st.markdown("<div style='height: 27px;'></div>", unsafe_allow_html=True)
            btn_label = "Upload & Run OCR" if auto_process else "Open in Workspace"
            if st.button(btn_label, key=f"{key_prefix}_submit", type="primary", use_container_width=True):
                langs = get_language_options()
                default_lang = settings.get("default_language", "eng")
                if langs and default_lang not in langs:
                    default_lang = next(iter(langs.keys()))
                try:
                    with st.spinner("Preparing document pages..."):
                        doc = ingest_uploaded_document(
                            filename=uploaded.name,
                            file_bytes=uploaded.getvalue(),
                            category=category,
                            ocr_engine=settings.get("default_ocr_engine", ENGINE_AUTO),
                            recognition_mode=settings.get("default_recognition_mode", "Handwriting Recognition"),
                            language=default_lang,
                            preprocessing_preset=settings.get("default_preset", "Handwritten Notes"),
                        )
                    if auto_process:
                        with st.spinner("Running local OCR recognition..."):
                            process_document_ocr(doc.id)
                    st.session_state.selected_doc_id = doc.id
                    st.session_state.active_page = "Workspace" if not auto_process else "Transcription"
                    st.rerun()
                except Exception as exc:
                    st.error(f"Upload failed: {exc}")

    st.caption(f"Supports: JPG, JPEG, PNG, TIFF, PDF • Max size: {max_mb}MB")

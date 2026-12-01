"""Page 5 — Batch Processing: Multi-file upload, queue table, retry, and summary."""

from __future__ import annotations

import streamlit as st

from components.status_badge import render_status_badge_html
from config.settings import DOCUMENT_CATEGORIES, PREPROCESSING_PRESETS
from database.repository import get_all_settings, list_batch_items
from ocr.engine import get_available_engines, get_engine_diagnostics, get_language_options
from services.batch_service import enqueue_and_run_batch, remove_batch_item, retry_batch_item


def render_batch_processing_page(search_query: str = "") -> None:
    """Render Page 5 — Batch Processing."""
    settings = get_all_settings()
    diag = get_engine_diagnostics()
    lang_options = get_language_options()
    engines = get_available_engines()

    with st.container(border=True):
        st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Batch Configuration & Multi-File Upload</div>', unsafe_allow_html=True)

        uploaded_files = st.file_uploader(
            "Select multiple handwritten or printed documents (JPG, JPEG, PNG, TIFF, PDF)",
            type=["jpg", "jpeg", "png", "tif", "tiff", "pdf"],
            accept_multiple_files=True,
            key="batch_multi_upload",
        )

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            def_eng = settings.get("default_ocr_engine", engines[0])
            eng_idx = engines.index(def_eng) if def_eng in engines else 0
            engine = st.selectbox(
                "Recognition Engine",
                options=engines,
                index=eng_idx,
                key="batch_engine",
            )
        with c2:
            mode = st.selectbox(
                "Recognition Mode",
                options=["Handwriting Recognition", "Printed Text OCR"],
                key="batch_mode",
            )
        with c3:
            if lang_options:
                codes = list(lang_options.keys())
                lang = st.selectbox(
                    "Language",
                    options=codes,
                    format_func=lambda c: lang_options[c],
                    key="batch_lang",
                )
            else:
                lang = "eng"
                st.warning("No OCR language installed.")
        with c4:
            preset = st.selectbox(
                "Preprocessing Preset",
                options=list(PREPROCESSING_PRESETS.keys()),
                key="batch_preset",
            )

        b_cat, b_btn = st.columns([1.4, 1], vertical_alignment="bottom")
        with b_cat:
            category = st.selectbox("Assign Category", options=DOCUMENT_CATEGORIES, key="batch_category")
        with b_btn:
            start_disabled = (not uploaded_files) or (not diag["available"])
            if st.button("Start Batch", key="batch_start_btn", type="primary", disabled=start_disabled, use_container_width=True):
                file_tuples = [(f.name, f.getvalue()) for f in uploaded_files]
                status_line = st.empty()

                def on_progress(idx: int, total: int, fname: str) -> None:
                    status_line.info(f"Processing document {idx} of {total}: {fname}")

                batch_id, items = enqueue_and_run_batch(
                    files=file_tuples,
                    category=category,
                    ocr_engine=engine,
                    recognition_mode=mode,
                    language=lang,
                    preprocessing_preset=preset,
                    progress_callback=on_progress,
                )
                st.session_state.last_batch_id = batch_id
                status_line.empty()
                st.rerun()

    # Queue Table
    all_items = list_batch_items()
    if search_query.strip():
        q = search_query.strip().lower()
        all_items = [i for i in all_items if q in i.filename.lower() or q in i.status.lower()]

    last_batch_id = st.session_state.get("last_batch_id")
    if last_batch_id:
        batch_subset = [i for i in all_items if i.batch_id == last_batch_id]
        if batch_subset:
            ok_cnt = sum(1 for i in batch_subset if i.status == "Completed")
            warn_cnt = sum(1 for i in batch_subset if i.status == "Completed with warnings")
            fail_cnt = sum(1 for i in batch_subset if i.status == "Failed")
            total_dur = sum(i.duration_sec or 0.0 for i in batch_subset)
            st.success(
                f"Batch Summary ({last_batch_id}): {len(batch_subset)} total • "
                f"{ok_cnt} completed • {warn_cnt} with warnings • {fail_cnt} failed • "
                f"Total processing duration: {total_dur:.2f}s"
            )

    with st.container(border=True):
        st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Batch Processing Queue</div>', unsafe_allow_html=True)

        if not all_items:
            st.markdown(
                """
                <div class="lekhivra-empty-state">
                    <div style="font-size:14.5px;font-weight:600;color:#172B4D;">Batch queue is empty</div>
                    <div style="font-size:13px;color:#52657D;margin-top:4px;">
                        Select multiple files above and click <strong>Start Batch</strong> to process them sequentially.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            return

        hdr = st.columns([2.0, 0.7, 1.3, 0.85, 1.8])
        hdr[0].markdown("**Document**")
        hdr[1].markdown("**Pages**")
        hdr[2].markdown("**Status**")
        hdr[3].markdown("**Duration**")
        hdr[4].markdown("**Action**")
        st.markdown('<div style="border-bottom:1px solid #DFE8F1;margin:2px 0 6px 0;"></div>', unsafe_allow_html=True)

        for item in all_items[:30]:
            row = st.columns([2.0, 0.7, 1.3, 0.85, 1.8], vertical_alignment="center")
            with row[0]:
                st.markdown(f'<div style="font-size:13.5px;font-weight:600;color:#172B4D;">{item.filename}</div>', unsafe_allow_html=True)
                if item.warning_or_error:
                    st.caption(item.warning_or_error[:110])
            with row[1]:
                st.markdown(f'<span style="font-size:13px;color:#172B4D;">{item.page_count}</span>', unsafe_allow_html=True)
            with row[2]:
                st.markdown(render_status_badge_html(item.status), unsafe_allow_html=True)
            with row[3]:
                dur_str = f"{item.duration_sec:.2f}s" if item.duration_sec is not None else "-"
                st.markdown(f'<span style="font-size:13px;color:#52657D;">{dur_str}</span>', unsafe_allow_html=True)
            with row[4]:
                ac1, ac2, ac3 = st.columns(3)
                with ac1:
                    if item.document_id is not None and item.status in ("Completed", "Completed with warnings"):
                        if st.button("Open", key=f"b_open_{item.id}", use_container_width=True):
                            st.session_state.selected_doc_id = item.document_id
                            st.session_state.active_page = "Transcription"
                            st.rerun()
                with ac2:
                    if item.document_id is not None and item.status in ("Failed", "Completed with warnings"):
                        if st.button("Retry", key=f"b_retry_{item.id}", use_container_width=True):
                            with st.spinner(f"Retrying {item.filename}..."):
                                retry_batch_item(item.id)
                            st.rerun()
                with ac3:
                    if item.status == "Failed":
                        if st.button("Remove", key=f"b_rem_{item.id}", use_container_width=True):
                            remove_batch_item(item.id)
                            st.rerun()
            st.markdown('<div style="border-bottom:1px solid #EEF3F8;margin:4px 0;"></div>', unsafe_allow_html=True)

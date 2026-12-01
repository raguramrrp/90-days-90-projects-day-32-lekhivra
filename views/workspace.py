"""Page 2 — Document Workspace: Upload, interactive image adjustments, preprocessing, and OCR execution."""

from __future__ import annotations

import json

import streamlit as st

from components.document_viewer import render_document_viewer
from components.status_badge import render_category_badge_html, render_status_badge_html
from config.settings import DEFAULT_MAX_UPLOAD_MB, DOCUMENT_CATEGORIES, PREPROCESSING_PRESETS
from database.repository import get_all_settings, get_document, get_document_pages, list_documents
from ocr.engine import get_available_engines, get_engine_diagnostics, get_language_options, should_use_trocr
from services.document_service import ingest_uploaded_document, process_document_ocr, resolve_preprocessing_options


def render_workspace_page(search_query: str = "") -> None:
    """Render Page 2 — Document Workspace."""
    settings = get_all_settings()
    max_mb = int(settings.get("max_upload_mb", str(DEFAULT_MAX_UPLOAD_MB)))
    diag = get_engine_diagnostics()
    lang_options = get_language_options()

    if not diag["available"]:
        st.error(
            "Tesseract OCR executable was not detected on this system. "
            "Install Tesseract OCR or set TESSERACT_CMD in your .env file to enable recognition."
        )

    docs, _ = list_documents(search_query=search_query)

    # Top selector bar so user can switch between existing documents or upload a new one
    if docs:
        doc_map = {d.id: d for d in docs}
        current_id = st.session_state.get("selected_doc_id")
        if current_id not in doc_map:
            current_id = docs[0].id
            st.session_state.selected_doc_id = current_id

        sel_col, meta_col = st.columns([2.2, 2.5], vertical_alignment="center")
        with sel_col:
            chosen_id = st.selectbox(
                "Active Workspace Document",
                options=list(doc_map.keys()),
                index=list(doc_map.keys()).index(current_id),
                format_func=lambda did: f"{doc_map[did].filename} ({doc_map[did].page_count} pg • {doc_map[did].status})",
                key="ws_active_doc_select",
            )
            if chosen_id != current_id:
                st.session_state.selected_doc_id = chosen_id
                st.rerun()
        with meta_col:
            active_doc = get_document(chosen_id)
            if active_doc:
                st.markdown(
                    f'<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding-top:18px;">'
                    f'{render_category_badge_html(active_doc.category)}'
                    f'{render_status_badge_html(active_doc.status)}'
                    f'<span style="font-size:12.5px;color:#52657D;">{active_doc.page_count} page(s) • {active_doc.file_extension.upper()}</span>'
                    f"</div>",
                    unsafe_allow_html=True,
                )
    else:
        active_doc = None

    left_panel, right_panel = st.columns([1.35, 1.0], gap="medium")

    # LEFT PANEL: Document Input, Preview, Page Navigation, Zoom, Rotate, Crop, Original/Processed Toggle
    with left_panel:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Document Input & Preview</div>', unsafe_allow_html=True)

            with st.expander("Upload New Document (JPG, JPEG, PNG, TIFF, PDF)", expanded=(active_doc is None)):
                uploaded = st.file_uploader(
                    "Choose a file to load into Workspace",
                    type=["jpg", "jpeg", "png", "tif", "tiff", "pdf"],
                    key="ws_file_uploader",
                    help=f"Max size: {max_mb}MB",
                )
                u1, u2 = st.columns([1.2, 1])
                with u1:
                    upload_cat = st.selectbox("Category", options=DOCUMENT_CATEGORIES, key="ws_upload_cat")
                with u2:
                    st.markdown("<div style='height:27px;'></div>", unsafe_allow_html=True)
                    if st.button("Load into Workspace", key="ws_upload_btn", type="primary", disabled=(uploaded is None), use_container_width=True):
                        default_lang = settings.get("default_language", "eng")
                        if lang_options and default_lang not in lang_options:
                            default_lang = next(iter(lang_options.keys()))
                        try:
                            with st.spinner("Preparing document pages..."):
                                new_doc = ingest_uploaded_document(
                                    filename=uploaded.name,
                                    file_bytes=uploaded.getvalue(),
                                    category=upload_cat,
                                    ocr_engine=settings.get("default_ocr_engine", "Tesseract OCR (Local)"),
                                    recognition_mode=settings.get("default_recognition_mode", "Handwriting Recognition"),
                                    language=default_lang,
                                    preprocessing_preset=settings.get("default_preset", "Handwritten Notes"),
                                )
                            st.session_state.selected_doc_id = new_doc.id
                            st.success(f"Loaded '{new_doc.filename}' ({new_doc.page_count} page(s)).")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Preparing document failed: {exc}")

            if active_doc is None:
                st.markdown(
                    """
                    <div class="lekhivra-empty-state">
                        <div style="font-size:14px;font-weight:600;color:#172B4D;">No document selected</div>
                        <div style="font-size:13px;color:#52657D;margin-top:4px;">
                            Upload a JPG, JPEG, PNG, TIFF, or PDF file above to inspect pages and run recognition.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                current_page_num = 1
                page_transform = {}
            else:
                pages = get_document_pages(active_doc.id)
                st.caption(f"Document: **{active_doc.filename}** | Total Pages: **{active_doc.page_count}**")
                live_opts = st.session_state.get("ws_live_preprocess_opts")
                current_page_num, page_transform = render_document_viewer(
                    doc_id=active_doc.id,
                    pages=pages,
                    key_prefix="ws",
                    allow_crop=True,
                    live_preprocess_options=live_opts,
                )

    # RIGHT PANEL: Recognition Configuration & Processing Controls
    with right_panel:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:10px;">Recognition Configuration</div>', unsafe_allow_html=True)

            engines = get_available_engines()
            cur_engine = active_doc.ocr_engine if active_doc and active_doc.ocr_engine in engines else settings.get("default_ocr_engine", engines[0])
            if cur_engine not in engines:
                cur_engine = engines[0]
            ocr_engine = st.selectbox(
                "Recognition Engine",
                options=engines,
                index=engines.index(cur_engine),
                key="ws_ocr_engine",
                help="Auto uses Microsoft TrOCR (microsoft/trocr-base-handwritten) for English Handwriting Recognition and Tesseract v5 for Printed Text OCR.",
            )

            default_mode = active_doc.recognition_mode if active_doc else settings.get("default_recognition_mode", "Handwriting Recognition")
            mode_options = ["Handwriting Recognition", "Printed Text OCR"]
            mode_idx = mode_options.index(default_mode) if default_mode in mode_options else 0
            recognition_mode = st.radio(
                "Recognition Mode",
                options=mode_options,
                index=mode_idx,
                horizontal=True,
                key="ws_rec_mode",
            )

            if lang_options:
                lang_codes = list(lang_options.keys())
                cur_lang = active_doc.language if active_doc and active_doc.language in lang_codes else settings.get("default_language", lang_codes[0])
                if cur_lang not in lang_codes:
                    cur_lang = lang_codes[0]
                language = st.selectbox(
                    "Installed Model Language",
                    options=lang_codes,
                    index=lang_codes.index(cur_lang),
                    format_func=lambda code: lang_options[code],
                    key="ws_lang",
                    help="Only languages detected in your local Tesseract tessdata directory are listed.",
                )
            else:
                language = "eng"
                st.warning("No installed OCR languages detected.")

            preset_names = list(PREPROCESSING_PRESETS.keys())
            cur_preset = active_doc.preprocessing_preset if active_doc and active_doc.preprocessing_preset in preset_names else settings.get("default_preset", "Handwritten Notes")
            preset = st.selectbox(
                "Preprocessing Preset",
                options=preset_names,
                index=preset_names.index(cur_preset),
                key="ws_preset",
            )

            base_opts = resolve_preprocessing_options(preset)
            if active_doc and preset == active_doc.preprocessing_preset and active_doc.preprocessing_options_json:
                try:
                    saved_opts = json.loads(active_doc.preprocessing_options_json)
                    if isinstance(saved_opts, dict) and saved_opts:
                        base_opts.update(saved_opts)
                except json.JSONDecodeError:
                    pass

            st.markdown("**Processing Options**")
            opt1, opt2 = st.columns(2)
            with opt1:
                noise_reduction = st.checkbox(
                    "Noise Reduction",
                    value=bool(base_opts.get("noise_reduction", True)),
                    key=f"ws_opt_noise_{preset}",
                )
                contrast_enh = st.checkbox(
                    "Contrast Enhancement",
                    value=bool(base_opts.get("contrast_enhancement", True)),
                    key=f"ws_opt_contrast_{preset}",
                )
            with opt2:
                deskew = st.checkbox(
                    "Deskew",
                    value=bool(base_opts.get("deskew", True)),
                    key=f"ws_opt_deskew_{preset}",
                )
                thresholding = st.checkbox(
                    "Image Thresholding",
                    value=bool(base_opts.get("thresholding", True)),
                    key=f"ws_opt_thresh_{preset}",
                )

            effective_opts = {
                **base_opts,
                "noise_reduction": noise_reduction,
                "deskew": deskew,
                "contrast_enhancement": contrast_enh,
                "thresholding": thresholding,
            }
            st.session_state.ws_live_preprocess_opts = effective_opts

            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

            # Processing State Display (Real states: Waiting, Preparing document, Processing, Completed, Failed)
            if active_doc:
                st.markdown(
                    f'<div style="display:flex;align-items:center;justify-content:space-between;'
                    f'background:#F2F7FD;border:1px solid #DFE8F1;border-radius:8px;padding:10px 12px;margin-bottom:12px;">'
                    f'<span style="font-size:13px;font-weight:600;color:#172B4D;">Pipeline Status</span>'
                    f'{render_status_badge_html(active_doc.status)}'
                    f"</div>",
                    unsafe_allow_html=True,
                )
                if active_doc.status == "Failed" and active_doc.error_message:
                    st.error(f"Last run failed: {active_doc.error_message}")
                elif active_doc.status == "Completed with warnings" and active_doc.error_message:
                    st.warning(active_doc.error_message)
                elif active_doc.status == "Completed" and active_doc.processing_time_sec is not None:
                    st.caption(f"Last run completed in {active_doc.processing_time_sec:.2f}s across {active_doc.page_count} page(s).")

            if should_use_trocr(ocr_engine, recognition_mode, language):
                cache_note = "cached locally" if diag.get("trocr_cached") else "first run downloads ~1.3 GB model"
                st.caption(f"Active handwriting model: `{diag.get('trocr_model_id')}` with OpenCV line segmentation ({cache_note}).")

            start_disabled = (active_doc is None) or (not diag["available"])
            if st.button("Start Recognition", key="ws_start_ocr", type="primary", disabled=start_disabled, use_container_width=True):
                transforms = {current_page_num: page_transform} if page_transform else None
                status_box = st.empty()
                try:
                    prog_bar = st.progress(0.05, text="Preparing document...")

                    def _ws_prog(p_idx: int, p_tot: int, l_done: int, l_tot: int) -> None:
                        frac = ((p_idx - 1) + (l_done / max(1, l_tot))) / max(1, p_tot)
                        prog_bar.progress(min(0.99, max(0.05, frac)), text=f"Page {p_idx}/{p_tot} — decoded {l_done}/{l_tot} lines")

                    if should_use_trocr(ocr_engine, recognition_mode, language):
                        status_box.info("Segmenting handwritten lines and running TrOCR handwriting AI...")
                    else:
                        status_box.info("Applying OpenCV preprocessing and running Tesseract OCR...")
                    result_doc = process_document_ocr(
                        document_id=active_doc.id,
                        ocr_engine=ocr_engine,
                        recognition_mode=recognition_mode,
                        language=language,
                        preprocessing_preset=preset,
                        preprocessing_options=effective_opts,
                        page_transforms=transforms,
                        progress_callback=_ws_prog,
                    )
                    prog_bar.progress(1.0, text="Completed")
                    status_box.success(
                        f"Completed in {result_doc.processing_time_sec:.2f}s. Ready to review in Transcription Editor."
                    )
                    st.rerun()
                except Exception as exc:
                    status_box.error(f"Failed: {exc}")

            if active_doc and active_doc.status in ("Completed", "Completed with warnings"):
                st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
                if st.button("Open in Transcription Editor →", key="ws_open_transcription", type="secondary", use_container_width=True):
                    st.session_state.selected_doc_id = active_doc.id
                    st.session_state.active_page = "Transcription"
                    st.rerun()

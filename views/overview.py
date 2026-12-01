"""Page 1 — Overview Dashboard matching the LEKHIVRA reference composition."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from components.charts import build_processed_vs_corrected_chart
from components.icons import svg_icon, welcome_banner_illustration_svg
from components.metric_cards import render_metric_card
from components.status_badge import render_category_badge_html, render_status_badge_html
from components.uploader import render_quick_upload_panel
from config.settings import DOCUMENT_CATEGORIES
from database.repository import get_all_settings, list_documents
from ocr.engine import ENGINE_AUTO, get_language_options
from services.analytics_service import compute_dashboard_kpis, get_processing_trend_df
from services.document_service import (
    build_document_export,
    ingest_uploaded_document,
    process_document_ocr,
    remove_document_and_files,
)
from services.sample_data import load_demo_dataset


@st.dialog("Upload Document to LEKHIVRA")
def _upload_document_dialog() -> None:
    """Real file upload modal triggered from the Welcome banner."""
    settings = get_all_settings()
    max_mb = int(settings.get("max_upload_mb", "20"))
    st.caption(f"Upload a handwritten or printed document (JPG, JPEG, PNG, TIFF, PDF • Max {max_mb}MB).")
    uploaded = st.file_uploader(
        "Select document file",
        type=["jpg", "jpeg", "png", "tif", "tiff", "pdf"],
        key="modal_upload_file",
    )
    c1, c2 = st.columns(2)
    with c1:
        category = st.selectbox("Category", options=DOCUMENT_CATEGORIES, key="modal_upload_cat")
    with c2:
        mode = st.selectbox(
            "Recognition Mode",
            options=["Handwriting Recognition", "Printed Text OCR"],
            key="modal_upload_mode",
        )
    run_now = st.checkbox("Run OCR immediately after upload", value=True, key="modal_upload_run_now")

    if uploaded is not None:
        if st.button("Upload Document", type="primary", key="modal_upload_confirm", use_container_width=True):
            langs = get_language_options()
            lang = settings.get("default_language", "eng")
            if langs and lang not in langs:
                lang = next(iter(langs.keys()))
            try:
                status_area = st.empty()
                status_area.info("Preparing document pages...")
                doc = ingest_uploaded_document(
                    filename=uploaded.name,
                    file_bytes=uploaded.getvalue(),
                    category=category,
                    ocr_engine=settings.get("default_ocr_engine", ENGINE_AUTO),
                    recognition_mode=mode,
                    language=lang,
                    preprocessing_preset=settings.get("default_preset", "Handwritten Notes"),
                )
                if run_now:
                    prog_bar = st.progress(0.05, text="Initializing local recognition...")

                    def _on_prog(p_idx: int, p_tot: int, l_done: int, l_tot: int) -> None:
                        frac = ((p_idx - 1) + (l_done / max(1, l_tot))) / max(1, p_tot)
                        prog_bar.progress(min(0.99, max(0.05, frac)), text=f"Page {p_idx}/{p_tot} — decoded {l_done}/{l_tot} lines")

                    if mode == "Handwriting Recognition":
                        status_area.info("Running TrOCR handwriting recognition...")
                    else:
                        status_area.info("Running Tesseract OCR...")
                    process_document_ocr(doc.id, recognition_mode=mode, language=lang, progress_callback=_on_prog)
                    prog_bar.progress(1.0, text="Completed")
                    st.session_state.active_page = "Transcription"
                else:
                    st.session_state.active_page = "Workspace"
                st.session_state.selected_doc_id = doc.id
                st.rerun()
            except Exception as exc:
                st.error(f"Could not upload document: {exc}")


def render_overview_page(search_query: str = "") -> None:
    """Render Page 1 — Overview Dashboard."""
    settings = get_all_settings()
    kpis = compute_dashboard_kpis()

    # 1. Welcome Banner
    art_svg = welcome_banner_illustration_svg()
    with st.container(key="ov_welcome_banner"):
        wb_left, wb_right = st.columns([1.85, 1.0], vertical_alignment="center")
        with wb_left:
            st.markdown(
                """
                <div>
                    <h1 class="lekhivra-welcome-title">Welcome to LEKHIVRA</h1>
                    <p class="lekhivra-welcome-sub">Digitise, analyse and organise handwritten documents with AI.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            b1, b2, _ = st.columns([1.15, 1.0, 1.4])
            with b1:
                if st.button("Upload Document", key="ov_banner_upload", type="primary", use_container_width=True):
                    _upload_document_dialog()
            with b2:
                if st.button("View Demo", key="ov_banner_demo", type="secondary", use_container_width=True):
                    with st.spinner("Generating sample handwritten documents and running local OCR..."):
                        added = load_demo_dataset()
                    if added > 0:
                        st.toast(f"Loaded and OCR-processed {added} sample document(s).", icon="✅")
                    else:
                        st.toast("Sample demo documents are already loaded in your workspace.", icon="ℹ️")
                    st.rerun()
        with wb_right:
            st.markdown(f'<div class="lekhivra-welcome-art">{art_svg}</div>', unsafe_allow_html=True)

    st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

    # 2. Four Compact Horizontal Metric Panels
    m1, m2, m3, m4 = st.columns(4)
    deltas = kpis["deltas"]
    with m1:
        render_metric_card(
            label="Total Documents",
            value=str(kpis["total_documents"]),
            icon_name="file-text",
            icon_bg="#E8F2FC",
            icon_color="#267EAD",
            delta_pct=deltas.get("documents"),
            subtext="Empty workspace" if kpis["total_documents"] == 0 else "",
        )
    with m2:
        render_metric_card(
            label="Pages Processed",
            value=str(kpis["pages_processed"]),
            icon_name="files",
            icon_bg="#F0F5FA",
            icon_color="#174F75",
            delta_pct=deltas.get("pages"),
        )
    with m3:
        render_metric_card(
            label="Successfully Processed",
            value=str(kpis["successful_jobs"]),
            icon_name="check-circle",
            icon_bg="#E7F7F3",
            icon_color="#25A58B",
            delta_pct=deltas.get("successful"),
        )
    with m4:
        avg_str = f"{kpis['avg_processing_time_sec']:.1f}s" if kpis["avg_processing_time_sec"] > 0 else "0.0s"
        render_metric_card(
            label="Avg. Processing Time",
            value=avg_str,
            icon_name="clock",
            icon_bg="#FEF6E7",
            icon_color="#D58A26",
            delta_pct=deltas.get("avg_time"),
            invert_delta_color=True,
        )

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # 3. Main Two-Column Section: Recent Documents & Document Analytics
    col_recent, col_chart = st.columns([1.45, 1.0], gap="medium")

    with col_recent:
        with st.container(border=True):
            hdr_l, hdr_r = st.columns([3, 1], vertical_alignment="center")
            with hdr_l:
                clock_svg = svg_icon("clock", color="#174F75", size=18)
                st.markdown(
                    f'<div class="lekhivra-section-heading">{clock_svg}<span>Recent Documents</span></div>',
                    unsafe_allow_html=True,
                )
            with hdr_r:
                if st.button("View All →", key="ov_view_all", type="secondary", use_container_width=True):
                    st.session_state.active_page = "Archive"
                    st.rerun()

            recent_docs, total_recent = list_documents(search_query=search_query, limit=5)

            if not recent_docs:
                st.markdown(
                    """
                    <div class="lekhivra-empty-state">
                        <div style="font-size: 14.5px; font-weight: 600; color: #172B4D; margin-bottom: 4px;">
                            No documents processed yet
                        </div>
                        <div style="font-size: 13px; color: #52657D;">
                            Upload a handwritten note, scanned form, or PDF below, or click <strong>View Demo</strong> above to process sample documents.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                # Header row
                h_cols = st.columns([0.46, 1.65, 1.02, 1.05, 0.95, 1.42])
                h_cols[0].markdown("**File**")
                h_cols[1].markdown("**Document Name**")
                h_cols[2].markdown("**Category**")
                h_cols[3].markdown("**Processed On**")
                h_cols[4].markdown("**Status**")
                h_cols[5].markdown("**Actions**")
                st.markdown('<div style="border-bottom:1px solid #DFE8F1; margin: 2px 0 6px 0;"></div>', unsafe_allow_html=True)

                default_fmt = settings.get("default_export_format", "TXT")
                for doc in recent_docs:
                    r_cols = st.columns([0.46, 1.65, 1.02, 1.05, 0.95, 1.42], vertical_alignment="center")
                    with r_cols[0]:
                        if doc.thumbnail_path and Path(doc.thumbnail_path).exists():
                            st.image(doc.thumbnail_path, width=38)
                        else:
                            st.markdown(svg_icon("file-text", "#52657D", 22), unsafe_allow_html=True)
                    with r_cols[1]:
                        st.markdown(
                            f'<div style="font-size:13.5px;font-weight:600;color:#172B4D;word-break:break-word;">{doc.filename}</div>',
                            unsafe_allow_html=True,
                        )
                    with r_cols[2]:
                        st.markdown(render_category_badge_html(doc.category), unsafe_allow_html=True)
                    with r_cols[3]:
                        dt = doc.processed_at or doc.uploaded_at
                        dt_str = dt.strftime("%b %d, %Y %H:%M") if dt else "Pending"
                        st.markdown(f'<span style="font-size:12.5px;color:#52657D;">{dt_str}</span>', unsafe_allow_html=True)
                    with r_cols[4]:
                        st.markdown(render_status_badge_html(doc.status), unsafe_allow_html=True)
                    with r_cols[5]:
                        a1, a2 = st.columns([1.1, 0.9])
                        with a1:
                            if st.button("View", key=f"ov_tr_{doc.id}", help="View transcription", use_container_width=True):
                                st.session_state.selected_doc_id = doc.id
                                st.session_state.active_page = "Transcription"
                                st.rerun()
                        with a2:
                            with st.popover("•••", use_container_width=True):
                                if st.button("Open in Workspace", key=f"ov_ws_{doc.id}", use_container_width=True):
                                    st.session_state.selected_doc_id = doc.id
                                    st.session_state.active_page = "Workspace"
                                    st.rerun()
                                exp_bytes, exp_name, exp_mime = build_document_export(doc, export_format=default_fmt)
                                st.download_button(
                                    f"Download ({default_fmt})",
                                    data=exp_bytes,
                                    file_name=exp_name,
                                    mime=exp_mime,
                                    key=f"ov_dl_{doc.id}",
                                    use_container_width=True,
                                )
                                if st.button("Reprocess OCR", key=f"ov_rp_{doc.id}", use_container_width=True):
                                    with st.spinner("Reprocessing..."):
                                        process_document_ocr(doc.id)
                                    st.rerun()
                                if st.button("Delete Document", key=f"ov_del_{doc.id}", use_container_width=True):
                                    remove_document_and_files(doc.id)
                                    st.rerun()
                    st.markdown('<div style="border-bottom:1px solid #EEF3F8; margin: 4px 0;"></div>', unsafe_allow_html=True)

    with col_chart:
        with st.container(border=True):
            ch_l, ch_r = st.columns([1.8, 1.1], vertical_alignment="center")
            with ch_l:
                chart_svg = svg_icon("bar-chart", color="#174F75", size=18)
                st.markdown(
                    f'<div class="lekhivra-section-heading">{chart_svg}<span>Document Analytics</span></div>',
                    unsafe_allow_html=True,
                )
            with ch_r:
                window_choice = st.selectbox(
                    "Range",
                    options=["Last 7 Days", "Last 30 Days"],
                    label_visibility="collapsed",
                    key="ov_chart_range",
                )
            days = 7 if window_choice == "Last 7 Days" else 30
            trend_df = get_processing_trend_df(days=days)
            if trend_df["processed"].sum() == 0 and trend_df["corrected"].sum() == 0:
                st.markdown(
                    """
                    <div class="lekhivra-empty-state" style="padding: 36px 16px;">
                        <div style="font-size: 13.5px; font-weight: 600; color: #172B4D;">No processing activity in this window</div>
                        <div style="font-size: 12.5px; color: #52657D; margin-top: 4px;">
                            Processed and manually corrected document counts will plot here automatically.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                fig = build_processed_vs_corrected_chart(trend_df, height=255)
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # 4. Bottom Dashboard Section: Upload Dropzone | Quick Actions | Privacy Card
    b_left, b_mid, b_right = st.columns([1.15, 1.35, 1.0], gap="medium")

    with b_left:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Upload Document</div>', unsafe_allow_html=True)
            render_quick_upload_panel(key_prefix="ov_bottom_up", auto_process=False)

    with b_mid:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:10px;">Quick Actions</div>', unsafe_allow_html=True)
            qa1, qa2 = st.columns(2)
            with qa1:
                if st.button("Open Workspace", key="qa_workspace", use_container_width=True):
                    st.session_state.active_page = "Workspace"
                    st.rerun()
                if st.button("View Archive", key="qa_archive", use_container_width=True):
                    st.session_state.active_page = "Archive"
                    st.rerun()
            with qa2:
                if st.button("Go to Transcription", key="qa_transcription", use_container_width=True):
                    st.session_state.active_page = "Transcription"
                    st.rerun()
                if st.button("Check Analytics", key="qa_analytics", use_container_width=True):
                    st.session_state.active_page = "Analytics"
                    st.rerun()
            st.caption("Navigate directly to processing, editing, repository search, or usage metrics.")

    with b_right:
        shield_svg = svg_icon("shield-check", color="#15966B", size=24)
        lock_svg = svg_icon("lock", color="#174F75", size=18)
        st.markdown(
            f"""
            <div class="lekhivra-privacy-card">
                <div style="display:flex;align-items:center;justify-content:space-between;">
                    <span>{shield_svg}</span>
                    <span>{lock_svg}</span>
                </div>
                <div class="lekhivra-privacy-title">Your documents are safe!</div>
                <p class="lekhivra-privacy-text">
                    Processed locally with your privacy in mind. All OCR inference and file storage stay on your workstation.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

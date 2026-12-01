"""Page 4 — Document Archive: Searchable, filterable, paginated repository of processed documents."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st

from components.icons import svg_icon
from components.status_badge import render_category_badge_html, render_status_badge_html
from config.settings import DOCUMENT_CATEGORIES
from database.models import utc_now
from database.repository import get_all_settings, get_document, list_documents
from services.document_service import build_document_export, process_document_ocr, remove_document_and_files


@st.cache_data(max_entries=32, show_spinner=False)
def _cached_archive_export(doc_id: int, updated_key: str, export_format: str) -> tuple[bytes, str, str]:
    doc = get_document(doc_id)
    if doc is None:
        return b"", f"doc_{doc_id}.txt", "text/plain"
    return build_document_export(doc, export_format=export_format)


def render_archive_page(search_query: str = "") -> None:
    """Render Page 4 — Document Archive."""
    settings = get_all_settings()

    with st.container(border=True):
        f1, f2, f3, f4, f5 = st.columns([1.4, 1.15, 1.15, 1.15, 1.15])
        with f1:
            local_search = st.text_input(
                "Filter archive",
                value=search_query,
                placeholder="Search name or text...",
                key="arch_local_search",
            )
        with f2:
            cat_filter = st.selectbox(
                "Category",
                options=["All"] + DOCUMENT_CATEGORIES,
                key="arch_cat_filter",
            )
        with f3:
            status_filter = st.selectbox(
                "OCR Status",
                options=["All", "Completed", "Completed with warnings", "Processing", "Waiting", "Failed"],
                key="arch_status_filter",
            )
        with f4:
            date_preset = st.selectbox(
                "Uploaded Date",
                options=["All Time", "Last 7 Days", "Last 30 Days", "Last 90 Days"],
                key="arch_date_filter",
            )
        with f5:
            sort_by = st.selectbox(
                "Sort By",
                options=["Newest First", "Oldest First", "Name (A-Z)", "Name (Z-A)", "Pages (High-Low)", "Status"],
                key="arch_sort_by",
            )

    now = utc_now()
    start_dt = None
    end_dt = None
    if date_preset == "Last 7 Days":
        start_dt = now - timedelta(days=7)
        end_dt = now
    elif date_preset == "Last 30 Days":
        start_dt = now - timedelta(days=30)
        end_dt = now
    elif date_preset == "Last 90 Days":
        start_dt = now - timedelta(days=90)
        end_dt = now

    effective_query = local_search.strip() if local_search.strip() else search_query.strip()
    page_size = 8

    if "arch_page_num" not in st.session_state:
        st.session_state.arch_page_num = 1

    try:
        _, total_count = list_documents(
            search_query=effective_query,
            category=cat_filter,
            status=status_filter,
            start_date=start_dt,
            end_date=end_dt,
            sort_by=sort_by,
        )
    except Exception as exc:
        st.error(f"Could not query Document Archive: {exc}")
        return

    total_pages = max(1, math.ceil(total_count / page_size))
    current_page = max(1, min(total_pages, st.session_state.arch_page_num))
    st.session_state.arch_page_num = current_page
    offset = (current_page - 1) * page_size

    docs, _ = list_documents(
        search_query=effective_query,
        category=cat_filter,
        status=status_filter,
        start_date=start_dt,
        end_date=end_dt,
        sort_by=sort_by,
        limit=page_size,
        offset=offset,
    )

    with st.container(border=True):
        top_l, top_r = st.columns([2.5, 1.5], vertical_alignment="center")
        with top_l:
            st.markdown(
                f'<div class="lekhivra-section-heading">Repository ({total_count} document{"s" if total_count != 1 else ""})</div>',
                unsafe_allow_html=True,
            )
        with top_r:
            if st.button("+ Upload in Workspace", key="arch_new_doc", type="primary", use_container_width=True):
                st.session_state.active_page = "Workspace"
                st.rerun()

        if not docs:
            st.markdown(
                """
                <div class="lekhivra-empty-state">
                    <div style="font-size:14.5px;font-weight:600;color:#172B4D;">No documents found</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            return

        # Table header
        cols = st.columns([0.52, 1.7, 1.0, 1.05, 0.55, 1.05, 1.85])
        cols[0].markdown("**File**")
        cols[1].markdown("**Document Name**")
        cols[2].markdown("**Category**")
        cols[3].markdown("**Uploaded Date**")
        cols[4].markdown("**Pages**")
        cols[5].markdown("**OCR Status**")
        cols[6].markdown("**Actions**")
        st.markdown('<div style="border-bottom:1px solid #DFE8F1;margin:2px 0 6px 0;"></div>', unsafe_allow_html=True)

        default_fmt = settings.get("default_export_format", "TXT")
        for doc in docs:
            row = st.columns([0.52, 1.7, 1.0, 1.05, 0.55, 1.05, 1.85], vertical_alignment="center")
            with row[0]:
                if doc.thumbnail_path and Path(doc.thumbnail_path).exists():
                    st.image(doc.thumbnail_path, width=38)
                else:
                    st.markdown(svg_icon("file-text", "#52657D", 20), unsafe_allow_html=True)
            with row[1]:
                st.markdown(
                    f'<div style="font-size:13.5px;font-weight:600;color:#172B4D;word-break:break-word;">{doc.filename}</div>',
                    unsafe_allow_html=True,
                )
            with row[2]:
                st.markdown(render_category_badge_html(doc.category), unsafe_allow_html=True)
            with row[3]:
                dt_str = doc.uploaded_at.strftime("%b %d, %Y") if doc.uploaded_at else "-"
                st.markdown(f'<span style="font-size:12.5px;color:#52657D;">{dt_str}</span>', unsafe_allow_html=True)
            with row[4]:
                st.markdown(f'<span style="font-size:13px;font-weight:600;color:#172B4D;">{doc.page_count}</span>', unsafe_allow_html=True)
            with row[5]:
                st.markdown(render_status_badge_html(doc.status), unsafe_allow_html=True)
            with row[6]:
                a1, a2, a3 = st.columns([1.0, 1.0, 0.9])
                with a1:
                    if st.button("Open", key=f"arch_open_{doc.id}", help="Open in Workspace", use_container_width=True):
                        st.session_state.selected_doc_id = doc.id
                        st.session_state.active_page = "Workspace"
                        st.rerun()
                with a2:
                    if st.button("Edit", key=f"arch_edit_{doc.id}", help="Edit transcription", use_container_width=True):
                        st.session_state.selected_doc_id = doc.id
                        st.session_state.active_page = "Transcription"
                        st.rerun()
                with a3:
                    with st.popover("•••", use_container_width=True):
                        upd_key = doc.updated_at.isoformat() if doc.updated_at else ""
                        exp_bytes, exp_name, exp_mime = _cached_archive_export(doc.id, upd_key, default_fmt)
                        st.download_button(
                            f"Download ({default_fmt})",
                            data=exp_bytes,
                            file_name=exp_name,
                            mime=exp_mime,
                            key=f"arch_dl_{doc.id}",
                            use_container_width=True,
                        )
                        if st.button("Reprocess OCR", key=f"arch_reproc_{doc.id}", use_container_width=True):
                            try:
                                with st.spinner(f"Reprocessing {doc.filename}..."):
                                    process_document_ocr(doc.id)
                                st.toast(f"Reprocessed {doc.filename}", icon="✅")
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Reprocess failed: {exc}")
                        st.markdown('<div style="border-top:1px solid #DFE8F1;margin:6px 0;"></div>', unsafe_allow_html=True)
                        st.caption(f"Delete **{doc.filename}** permanently?")
                        if st.button("Confirm Delete", key=f"arch_confirm_del_{doc.id}", type="primary", use_container_width=True):
                            remove_document_and_files(doc.id)
                            if st.session_state.get("selected_doc_id") == doc.id:
                                st.session_state.pop("selected_doc_id", None)
                            st.rerun()

            st.markdown('<div style="border-bottom:1px solid #EEF3F8;margin:4px 0;"></div>', unsafe_allow_html=True)

        # Pagination bar
        p1, p2, p3 = st.columns([1, 2, 1], vertical_alignment="center")
        with p1:
            if st.button("← Previous Page", key="arch_prev_pg", disabled=(current_page <= 1), use_container_width=True):
                st.session_state.arch_page_num = current_page - 1
                st.rerun()
        with p2:
            st.markdown(
                f'<div style="text-align:center;font-size:13px;color:#52657D;">Page <strong>{current_page}</strong> of <strong>{total_pages}</strong></div>',
                unsafe_allow_html=True,
            )
        with p3:
            if st.button("Next Page →", key="arch_next_pg", disabled=(current_page >= total_pages), use_container_width=True):
                st.session_state.arch_page_num = current_page + 1
                st.rerun()

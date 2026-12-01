"""LEKHIVRA — AI-Powered Handwritten Document Recognition, Extraction & Intelligence System."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from components.header import render_top_header
from components.sidebar import render_sidebar
from config.settings import ASSETS_DIR, AUTO_SEED_DEMO, ensure_storage_dirs
from database.models import init_db
from database.repository import list_documents
from services.sample_data import generate_sample_files, load_demo_dataset
from views.analytics import render_analytics_page
from views.archive import render_archive_page
from views.batch_processing import render_batch_processing_page
from views.overview import render_overview_page
from views.settings import render_settings_page
from views.transcription import render_transcription_page
from views.workspace import render_workspace_page

st.set_page_config(
    page_title="LEKHIVRA — Document Intelligence",
    page_icon="L",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGE_HEADINGS = {
    "Workspace": "Document Workspace",
    "Transcription": "Transcription Editor",
    "Archive": "Document Archive",
    "Batch Processing": "Batch Processing",
    "Analytics": "Document Analytics",
    "Settings": "Settings",
}


@st.cache_data(show_spinner=False)
def _load_theme_css() -> str:
    css_path = Path(ASSETS_DIR) / "styles.css"
    return css_path.read_text(encoding="utf-8") if css_path.exists() else ""


def _inject_theme_css() -> None:
    css_text = _load_theme_css()
    if css_text:
        st.markdown(f"<style>{css_text}</style>", unsafe_allow_html=True)


def main() -> None:
    """Initialize LEKHIVRA database, render shared shell, and route to active view."""
    _inject_theme_css()

    if "lekhivra_bootstrapped" not in st.session_state:
        ensure_storage_dirs()
        init_db()
        generate_sample_files()
        if AUTO_SEED_DEMO:
            docs, _ = list_documents(limit=1)
            if not docs:
                load_demo_dataset()
        st.session_state.lekhivra_bootstrapped = True

    active_page = render_sidebar()
    search_query = render_top_header()

    if active_page in PAGE_HEADINGS:
        st.markdown(
            f'<h2 style="font-size:24px;font-weight:700;color:#172B4D;margin:0 0 12px 0;line-height:1.2;">'
            f'{PAGE_HEADINGS[active_page]}</h2>',
            unsafe_allow_html=True,
        )

    if active_page == "Overview":
        render_overview_page(search_query=search_query)
    elif active_page == "Workspace":
        render_workspace_page(search_query=search_query)
    elif active_page == "Transcription":
        render_transcription_page(search_query=search_query)
    elif active_page == "Archive":
        render_archive_page(search_query=search_query)
    elif active_page == "Batch Processing":
        render_batch_processing_page(search_query=search_query)
    elif active_page == "Analytics":
        render_analytics_page(search_query=search_query)
    elif active_page == "Settings":
        render_settings_page(search_query=search_query)


if __name__ == "__main__":
    main()

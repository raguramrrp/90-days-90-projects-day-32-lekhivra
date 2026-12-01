"""Fixed left navigation sidebar shell for LEKHIVRA."""

from __future__ import annotations

import streamlit as st

from components.icons import load_brand_logo_svg, svg_icon
from config.settings import NAV_ITEMS


NAV_ICON_SVGS = {
    "Overview": ("nav_overview", "home"),
    "Workspace": ("nav_workspace", "scan"),
    "Transcription": ("nav_transcription", "edit"),
    "Archive": ("nav_archive", "folder"),
    "Batch Processing": ("nav_batch", "layers"),
    "Analytics": ("nav_analytics", "bar-chart"),
    "Settings": ("nav_settings", "settings"),
}


def render_sidebar() -> str:
    """Render the LEKHIVRA brand mark, 7-item navigation, and bottom info card."""
    if "active_page" not in st.session_state or st.session_state.active_page not in NAV_ITEMS:
        st.session_state.active_page = "Overview"

    logo_svg = load_brand_logo_svg()

    with st.sidebar:
        st.markdown(
            f"""
            <div class="lekhivra-brand" role="banner" aria-label="LEKHIVRA Document Intelligence">
                <div class="lekhivra-brand-logo">{logo_svg}</div>
                <div>
                    <div class="lekhivra-brand-title">LEKHIVRA</div>
                    <div class="lekhivra-brand-sub">Document Intelligence</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Inject inline SVG icons into sidebar buttons via Streamlit st-key-* classes
        icon_css_rules: list[str] = []
        for item in NAV_ITEMS:
            btn_key, icon_name = NAV_ICON_SVGS[item]
            is_active = st.session_state.active_page == item
            stroke = "#FFFFFF" if is_active else "#52657D"
            svg_raw = svg_icon(icon_name, color=stroke, size=17).replace('"', "'").replace("#", "%23")
            icon_css_rules.append(
                f'.st-key-{btn_key} button::before {{ content: ""; display: inline-block; width: 17px; height: 17px; '
                f'background-image: url("data:image/svg+xml,{svg_raw}"); background-size: contain; background-repeat: no-repeat; flex-shrink: 0; }}'
            )
        st.markdown(f"<style>{' '.join(icon_css_rules)}</style>", unsafe_allow_html=True)

        for item in NAV_ITEMS:
            btn_key, _ = NAV_ICON_SVGS[item]
            is_active = st.session_state.active_page == item
            if st.button(
                item,
                key=btn_key,
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state.active_page = item
                st.rerun()

        bulb_svg = svg_icon("lightbulb", color="#174F75", size=17)
        st.markdown(
            f"""
            <div class="lekhivra-sidebar-tip" role="note">
                <div class="lekhivra-sidebar-tip-icon">{bulb_svg}</div>
                <p class="lekhivra-sidebar-tip-text">Turn your handwritten notes into digital knowledge.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    return st.session_state.active_page

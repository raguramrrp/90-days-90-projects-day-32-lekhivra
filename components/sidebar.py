"""Fixed left navigation sidebar shell for LEKHIVRA (Day 31 balanced top-to-bottom layout)."""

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


def _select_nav_page(target_page: str) -> None:
    st.session_state.active_page = target_page


def render_sidebar() -> str:
    """Render the LEKHIVRA brand mark, 7-item navigation, and bottom contextual panel."""
    if "active_page" not in st.session_state or st.session_state.active_page not in NAV_ITEMS:
        st.session_state.active_page = "Overview"

    logo_svg = load_brand_logo_svg()

    with st.sidebar:
        st.markdown(
            f'<div class="lekhivra-brand" role="banner" aria-label="LEKHIVRA Document Intelligence">'
            f'<div class="lekhivra-brand-logo">{logo_svg}</div>'
            f'<div>'
            f'<div class="lekhivra-brand-title">LEKHIVRA</div>'
            f'<div class="lekhivra-brand-sub">Document Intelligence</div>'
            f'</div>'
            f'</div>',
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
            st.button(
                item,
                key=btn_key,
                type="primary" if is_active else "secondary",
                on_click=_select_nav_page,
                args=(item,),
                use_container_width=True,
            )

        bulb_svg = svg_icon("lightbulb", color="#174F75", size=17)
        st.markdown(
            f'<div class="lekhivra-sidebar-tip" role="note">'
            f'<div class="lekhivra-sidebar-tip-icon">{bulb_svg}</div>'
            f'<p class="lekhivra-sidebar-tip-text">Turn your handwritten notes into digital knowledge.</p>'
            f'<svg width="100%" height="22" viewBox="0 0 180 22" fill="none" xmlns="http://www.w3.org/2000/svg" style="display:block;margin-top:10px;border-radius:0 0 8px 8px;">'
            f'<path d="M0 14C45 4 95 20 180 8V22H0V14Z" fill="#D5E7F7"/>'
            f'<path d="M0 17C55 10 115 22 180 13V22H0V17Z" fill="#B9D7F2"/>'
            f'</svg>'
            f'</div>',
            unsafe_allow_html=True,
        )

    return st.session_state.active_page

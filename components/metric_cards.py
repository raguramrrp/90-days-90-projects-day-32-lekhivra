"""Compact horizontal metric panels for Overview and Analytics."""

from __future__ import annotations

from typing import Optional

import streamlit as st

from components.icons import svg_icon


def render_metric_card(
    label: str,
    value: str,
    icon_name: str,
    icon_bg: str,
    icon_color: str,
    delta_pct: Optional[float] = None,
    invert_delta_color: bool = False,
    subtext: str = "",
) -> None:
    """Render a compact horizontal metric panel adhering to LEKHIVRA design tokens."""
    icon_html = svg_icon(icon_name, color=icon_color, size=20)
    note_html = ""
    if delta_pct is not None:
        is_positive = delta_pct >= 0
        good = (not is_positive) if invert_delta_color else is_positive
        note_color = "#15966B" if good else "#D58A26"
        arrow = "↑" if is_positive else "↓"
        sign = "+" if delta_pct > 0 else ""
        note_html = f'<span class="lekhivra-metric-note" style="color: {note_color};">{arrow} {sign}{delta_pct}%</span>'
    elif subtext:
        note_html = f'<span class="lekhivra-metric-note" style="color: #8292A6; font-weight: 500;">{subtext}</span>'

    html = (
        f'<div class="lekhivra-metric-card">'
        f'<div class="lekhivra-metric-icon" style="background-color: {icon_bg};">{icon_html}</div>'
        f'<div>'
        f'<div class="lekhivra-metric-label">{label}</div>'
        f'<div class="lekhivra-metric-value-row">'
        f'<span class="lekhivra-metric-value">{value}</span>'
        f'{note_html}'
        f'</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

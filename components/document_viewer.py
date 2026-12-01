"""Reusable interactive document image viewer with contained scrollable zoom, icon toolbar, rotate, crop, and layer toggle."""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import Any, Optional

import streamlit as st
from PIL import Image

from components.icons import svg_icon
from database.models import DocumentPage
from ocr.preprocessing import crop_image_percent, preprocess_image, rotate_image


def _pil_to_base64_png(image: Image.Image) -> str:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def render_document_viewer(
    doc_id: int,
    pages: list[DocumentPage],
    key_prefix: str = "viewer",
    allow_crop: bool = False,
    live_preprocess_options: Optional[dict[str, Any]] = None,
) -> tuple[int, dict[str, Any]]:
    """
    Render an interactive page viewer for a document.

    Returns (current_page_number, transform_dict_for_page).
    """
    if not pages:
        st.info("No pages available for preview.")
        return 1, {}

    page_state_key = f"{key_prefix}_page_{doc_id}"
    zoom_key = f"{key_prefix}_zoom_{doc_id}"
    rot_key = f"{key_prefix}_rot_{doc_id}"
    view_mode_key = f"{key_prefix}_mode_{doc_id}"

    if page_state_key not in st.session_state:
        st.session_state[page_state_key] = 1
    if zoom_key not in st.session_state:
        st.session_state[zoom_key] = 100
    if rot_key not in st.session_state:
        st.session_state[rot_key] = 0
    if view_mode_key not in st.session_state:
        st.session_state[view_mode_key] = "Original"

    total_pages = len(pages)
    current_page_num = max(1, min(total_pages, int(st.session_state[page_state_key])))
    st.session_state[page_state_key] = current_page_num

    # Toolbar Row 1: Page navigation + Original/Processed toggle
    t1, t2, t3, t4 = st.columns([0.8, 1.4, 0.8, 1.8], vertical_alignment="center")
    with t1:
        if st.button("Prev", key=f"{key_prefix}_prev_{doc_id}", disabled=(current_page_num <= 1), use_container_width=True):
            st.session_state[page_state_key] = current_page_num - 1
            st.rerun()
    with t2:
        selected_page = st.selectbox(
            "Page",
            options=list(range(1, total_pages + 1)),
            index=current_page_num - 1,
            format_func=lambda p: f"Page {p} of {total_pages}",
            label_visibility="collapsed",
            key=f"{key_prefix}_pagesel_{doc_id}",
        )
        if selected_page != current_page_num:
            st.session_state[page_state_key] = selected_page
            st.rerun()
    with t3:
        if st.button("Next", key=f"{key_prefix}_next_{doc_id}", disabled=(current_page_num >= total_pages), use_container_width=True):
            st.session_state[page_state_key] = current_page_num + 1
            st.rerun()
    with t4:
        mode = st.radio(
            "Layer",
            options=["Original", "Processed"],
            index=0 if st.session_state[view_mode_key] == "Original" else 1,
            horizontal=True,
            label_visibility="collapsed",
            key=f"{key_prefix}_radio_{doc_id}",
        )
        st.session_state[view_mode_key] = mode

    # Icon-only CSS for Zoom & Rotate toolbar buttons
    k_zout = f"{key_prefix}_zout_{doc_id}"
    k_zrst = f"{key_prefix}_zrst_{doc_id}"
    k_zin = f"{key_prefix}_zin_{doc_id}"
    k_rotl = f"{key_prefix}_rotl_{doc_id}"
    k_rotr = f"{key_prefix}_rotr_{doc_id}"

    icon_defs = {
        k_zout: "zoom-out",
        k_zin: "zoom-in",
        k_rotl: "rotate-ccw",
        k_rotr: "rotate-cw",
    }
    css_rules: list[str] = []
    for btn_key, icon_name in icon_defs.items():
        svg_raw = svg_icon(icon_name, color="#174F75", size=17).replace('"', "'").replace("#", "%23")
        css_rules.append(
            f'.st-key-{btn_key} button {{ justify-content: center !important; align-items: center !important; padding: 0 !important; gap: 0 !important; }} '
            f'.st-key-{btn_key} button > div {{ display: none !important; }} '
            f'.st-key-{btn_key} button::before {{ content: ""; display: inline-block; width: 17px; height: 17px; '
            f'background-image: url("data:image/svg+xml,{svg_raw}"); background-size: contain; background-repeat: no-repeat; }}'
        )
    st.markdown(f"<style>{' '.join(css_rules)}</style>", unsafe_allow_html=True)

    # Toolbar Row 2: Icon-only Zoom & Rotate controls
    z1, z2, z3, z4, z5 = st.columns([1, 1, 1, 1, 1], vertical_alignment="center")
    with z1:
        if st.button("", key=k_zout, help="Zoom out", use_container_width=True):
            st.session_state[zoom_key] = max(50, st.session_state[zoom_key] - 15)
            st.rerun()
    with z2:
        if st.button(f"{st.session_state[zoom_key]}%", key=k_zrst, help="Reset zoom to 100%", use_container_width=True):
            st.session_state[zoom_key] = 100
            st.rerun()
    with z3:
        if st.button("", key=k_zin, help="Zoom in", use_container_width=True):
            st.session_state[zoom_key] = min(200, st.session_state[zoom_key] + 15)
            st.rerun()
    with z4:
        if st.button("", key=k_rotl, help="Rotate 90° counter-clockwise", use_container_width=True):
            st.session_state[rot_key] = (st.session_state[rot_key] - 90) % 360
            st.rerun()
    with z5:
        if st.button("", key=k_rotr, help="Rotate 90° clockwise", use_container_width=True):
            st.session_state[rot_key] = (st.session_state[rot_key] + 90) % 360
            st.rerun()

    crop_box = (0, 0, 100, 100)
    if allow_crop:
        with st.expander("Crop Region (%)", expanded=False):
            c1, c2 = st.columns(2)
            with c1:
                x_range = st.slider(
                    "Horizontal bounds (%)",
                    min_value=0,
                    max_value=100,
                    value=(0, 100),
                    key=f"{key_prefix}_cropx_{doc_id}_{current_page_num}",
                )
            with c2:
                y_range = st.slider(
                    "Vertical bounds (%)",
                    min_value=0,
                    max_value=100,
                    value=(0, 100),
                    key=f"{key_prefix}_cropy_{doc_id}_{current_page_num}",
                )
            if x_range[1] - x_range[0] >= 5 and y_range[1] - y_range[0] >= 5:
                crop_box = (x_range[0], y_range[0], x_range[1], y_range[1])

    page_obj = pages[current_page_num - 1]
    img_path = Path(page_obj.original_image_path)

    if st.session_state[view_mode_key] == "Processed" and page_obj.processed_image_path and Path(page_obj.processed_image_path).exists() and st.session_state[rot_key] == 0 and crop_box == (0, 0, 100, 100) and live_preprocess_options is None:
        display_img = Image.open(page_obj.processed_image_path).convert("RGB")
    elif img_path.exists():
        display_img = Image.open(img_path).convert("RGB")
        if st.session_state[rot_key] % 360 != 0:
            display_img = rotate_image(display_img, st.session_state[rot_key])
        if crop_box != (0, 0, 100, 100):
            display_img = crop_image_percent(display_img, *crop_box)
        if st.session_state[view_mode_key] == "Processed":
            if live_preprocess_options is not None:
                display_img, _ = preprocess_image(display_img, live_preprocess_options)
            elif page_obj.processed_image_path and Path(page_obj.processed_image_path).exists():
                display_img = Image.open(page_obj.processed_image_path).convert("RGB")
            else:
                display_img, _ = preprocess_image(display_img, {})
    else:
        st.error(f"Page image file not found on disk: {img_path.name}")
        return current_page_num, {"rotation_deg": st.session_state[rot_key], "crop_box": crop_box}

    # Resize large images slightly for fast browser preview while preserving legibility
    preview_img = display_img
    if max(preview_img.size) > 1400:
        preview_img = preview_img.copy()
        preview_img.thumbnail((1400, 1400), Image.Resampling.LANCZOS)

    zoom_pct = int(st.session_state[zoom_key])
    b64 = _pil_to_base64_png(preview_img)
    img_style = (
        f"width:{zoom_pct}%;max-width:none;height:auto;display:block;margin:0 auto;border-radius:4px;"
        if zoom_pct != 100
        else "width:100%;max-width:100%;height:auto;display:block;margin:0 auto;border-radius:4px;"
    )
    st.markdown(
        f'<div class="lekhivra-viewer-frame" style="width:100%;max-height:540px;overflow:auto;'
        f'border:1px solid #DFE8F1;border-radius:8px;background:#F7F9FC;padding:8px;">'
        f'<img src="data:image/png;base64,{b64}" alt="Page {current_page_num}" style="{img_style}" />'
        f'</div>'
        f'<div style="text-align:center;font-size:12px;color:#8292A6;margin-top:6px;">'
        f'Page {current_page_num} ({st.session_state[view_mode_key]}, {zoom_pct}%)'
        f'</div>',
        unsafe_allow_html=True,
    )

    return current_page_num, {
        "rotation_deg": st.session_state[rot_key],
        "crop_box": crop_box,
    }

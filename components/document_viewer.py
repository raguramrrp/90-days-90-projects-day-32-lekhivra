"""Reusable interactive document image viewer with instant cached preview, icon toolbar, rotate, crop, and layer toggle."""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path
from typing import Any, Optional

import streamlit as st
from PIL import Image

from components.icons import svg_icon
from database.models import DocumentPage
from ocr.preprocessing import crop_image_percent, preprocess_image, rotate_image


def get_document_page_transforms(doc_id: int, pages: list[DocumentPage]) -> dict[int, dict[str, Any]]:
    """Collect per-page rotation and crop transforms from shared session state."""
    transforms: dict[int, dict[str, Any]] = {}
    for p in pages:
        rot = int(st.session_state.get(f"doc_rot_{doc_id}_{p.page_number}", 0)) % 360
        crop = tuple(st.session_state.get(f"doc_crop_{doc_id}_{p.page_number}", (0, 0, 100, 100)))
        if rot != 0 or crop != (0, 0, 100, 100):
            transforms[p.page_number] = {"rotation_deg": rot, "crop_box": crop}
    return transforms


def reset_document_rotations(doc_id: int, pages: list[DocumentPage]) -> None:
    """Reset shared rotation state after OCR has persisted upright page images to disk."""
    for p in pages:
        st.session_state[f"doc_rot_{doc_id}_{p.page_number}"] = 0


def _cb_set_page(page_state_key: str, new_page: int) -> None:
    st.session_state[page_state_key] = new_page


def _cb_zoom_delta(zoom_key: str, delta: int) -> None:
    cur = int(st.session_state.get(zoom_key, 100))
    st.session_state[zoom_key] = max(50, min(200, cur + delta))


def _cb_zoom_reset(zoom_key: str) -> None:
    st.session_state[zoom_key] = 100


def _cb_rotate_delta(rot_key: str, delta: int) -> None:
    cur = int(st.session_state.get(rot_key, 0))
    st.session_state[rot_key] = (cur + delta) % 360


def _cb_set_mode(mode_key: str, radio_key: str) -> None:
    st.session_state[mode_key] = st.session_state.get(radio_key, "Original")


@st.cache_data(max_entries=48, show_spinner=False)
def _render_cached_preview_b64(
    orig_path_str: str,
    orig_mtime_ns: int,
    proc_path_str: str,
    proc_mtime_ns: int,
    view_mode: str,
    rot_deg: int,
    crop_box: tuple[int, int, int, int],
    opts_json: Optional[str],
) -> Optional[str]:
    """Build and cache a fast JPEG base64 preview string for instant zoom/rotate updates."""
    rot_norm = rot_deg % 360
    has_crop = crop_box != (0, 0, 100, 100)
    opts = json.loads(opts_json) if opts_json else None

    if (
        view_mode == "Processed"
        and proc_path_str
        and proc_mtime_ns > 0
        and rot_norm == 0
        and not has_crop
        and opts is None
        and Path(proc_path_str).exists()
    ):
        display_img = Image.open(proc_path_str).convert("RGB")
    elif Path(orig_path_str).exists():
        display_img = Image.open(orig_path_str).convert("RGB")
        if rot_norm != 0:
            display_img = rotate_image(display_img, rot_norm)
        if has_crop:
            display_img = crop_image_percent(display_img, *crop_box)
        if view_mode == "Processed":
            display_img, _ = preprocess_image(display_img, opts or {})
    else:
        return None

    if max(display_img.size) > 1400:
        display_img = display_img.copy()
        display_img.thumbnail((1400, 1400), Image.Resampling.BILINEAR)

    buf = io.BytesIO()
    display_img.save(buf, format="JPEG", quality=90, optimize=False)
    return base64.b64encode(buf.getvalue()).decode("ascii")


@st.fragment
def _viewer_controls_and_image_fragment(
    doc_id: int,
    current_page_num: int,
    page_obj: DocumentPage,
    key_prefix: str,
    allow_crop: bool,
    live_preprocess_options: Optional[dict[str, Any]],
) -> None:
    """Fragment wrapping Zoom, Rotate, Crop, and Preview so button clicks execute in <20ms."""
    zoom_key = f"doc_zoom_{doc_id}"
    rot_key = f"doc_rot_{doc_id}_{current_page_num}"
    crop_key = f"doc_crop_{doc_id}_{current_page_num}"
    mode_key = f"doc_mode_{doc_id}"

    if zoom_key not in st.session_state:
        st.session_state[zoom_key] = 100
    if rot_key not in st.session_state:
        st.session_state[rot_key] = 0
    if crop_key not in st.session_state:
        st.session_state[crop_key] = (0, 0, 100, 100)
    if mode_key not in st.session_state:
        st.session_state[mode_key] = "Original"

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

    # Toolbar Row 2: Icon-only Zoom & Rotate controls + Original/Processed layer switch
    z1, z2, z3, z4, z5, z6 = st.columns([0.75, 0.85, 0.75, 0.75, 0.75, 1.85], vertical_alignment="center")
    with z1:
        st.button(
            "",
            key=k_zout,
            help="Zoom out",
            on_click=_cb_zoom_delta,
            args=(zoom_key, -15),
            use_container_width=True,
        )
    with z2:
        st.button(
            f"{int(st.session_state[zoom_key])}%",
            key=k_zrst,
            help="Reset zoom to 100%",
            on_click=_cb_zoom_reset,
            args=(zoom_key,),
            use_container_width=True,
        )
    with z3:
        st.button(
            "",
            key=k_zin,
            help="Zoom in",
            on_click=_cb_zoom_delta,
            args=(zoom_key, 15),
            use_container_width=True,
        )
    with z4:
        st.button(
            "",
            key=k_rotl,
            help="Rotate 90° counter-clockwise",
            on_click=_cb_rotate_delta,
            args=(rot_key, -90),
            use_container_width=True,
        )
    with z5:
        st.button(
            "",
            key=k_rotr,
            help="Rotate 90° clockwise",
            on_click=_cb_rotate_delta,
            args=(rot_key, 90),
            use_container_width=True,
        )
    with z6:
        radio_key = f"{key_prefix}_radio_{doc_id}_{current_page_num}"
        mode = st.radio(
            "Layer",
            options=["Original", "Processed"],
            index=0 if st.session_state[mode_key] == "Original" else 1,
            horizontal=True,
            label_visibility="collapsed",
            key=radio_key,
            on_change=_cb_set_mode,
            args=(mode_key, radio_key),
        )
        st.session_state[mode_key] = mode

    crop_box: tuple[int, int, int, int] = tuple(st.session_state.get(crop_key, (0, 0, 100, 100)))
    if allow_crop:
        with st.expander("Crop Region (%)", expanded=False):
            c1, c2 = st.columns(2)
            with c1:
                x_range = st.slider(
                    "Horizontal bounds (%)",
                    min_value=0,
                    max_value=100,
                    value=(crop_box[0], crop_box[2]),
                    key=f"{key_prefix}_cropx_{doc_id}_{current_page_num}",
                )
            with c2:
                y_range = st.slider(
                    "Vertical bounds (%)",
                    min_value=0,
                    max_value=100,
                    value=(crop_box[1], crop_box[3]),
                    key=f"{key_prefix}_cropy_{doc_id}_{current_page_num}",
                )
            if x_range[1] - x_range[0] >= 5 and y_range[1] - y_range[0] >= 5:
                crop_box = (int(x_range[0]), int(y_range[0]), int(x_range[1]), int(y_range[1]))
            st.session_state[crop_key] = crop_box

    img_path = Path(page_obj.original_image_path)
    orig_mtime = img_path.stat().st_mtime_ns if img_path.exists() else 0
    proc_path_str = page_obj.processed_image_path or ""
    proc_mtime = Path(proc_path_str).stat().st_mtime_ns if proc_path_str and Path(proc_path_str).exists() else 0
    rot_deg = int(st.session_state[rot_key]) % 360
    opts_json = json.dumps(live_preprocess_options, sort_keys=True) if live_preprocess_options is not None else None

    b64 = _render_cached_preview_b64(
        orig_path_str=str(img_path),
        orig_mtime_ns=orig_mtime,
        proc_path_str=proc_path_str,
        proc_mtime_ns=proc_mtime,
        view_mode=st.session_state[mode_key],
        rot_deg=rot_deg,
        crop_box=crop_box,
        opts_json=opts_json,
    )
    if b64 is None:
        st.error(f"Page image file not found on disk: {img_path.name}")
        return

    zoom_pct = int(st.session_state[zoom_key])
    img_style = (
        f"width:{zoom_pct}%;max-width:none;height:auto;display:block;margin:0 auto;border-radius:4px;"
        if zoom_pct != 100
        else "width:100%;max-width:100%;height:auto;display:block;margin:0 auto;border-radius:4px;"
    )
    rot_note = f" • Rotated {rot_deg}°" if rot_deg != 0 else ""
    st.markdown(
        f'<div class="lekhivra-viewer-frame" style="width:100%;max-height:540px;overflow:auto;'
        f'border:1px solid #DFE8F1;border-radius:8px;background:#F7F9FC;padding:8px;">'
        f'<img src="data:image/jpeg;base64,{b64}" alt="Page {current_page_num}" style="{img_style}" />'
        f'</div>'
        f'<div style="text-align:center;font-size:12px;color:#8292A6;margin-top:6px;">'
        f'Page {current_page_num} ({st.session_state[mode_key]}, {zoom_pct}%{rot_note})'
        f'</div>',
        unsafe_allow_html=True,
    )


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

    page_state_key = f"doc_page_{doc_id}"
    if page_state_key not in st.session_state:
        st.session_state[page_state_key] = 1

    total_pages = len(pages)
    current_page_num = max(1, min(total_pages, int(st.session_state[page_state_key])))
    st.session_state[page_state_key] = current_page_num

    # Toolbar Row 1: Page navigation (updates full page so transcription editor stays in sync)
    t1, t2, t3 = st.columns([0.9, 1.8, 0.9], vertical_alignment="center")
    with t1:
        st.button(
            "Prev",
            key=f"{key_prefix}_prev_{doc_id}",
            disabled=(current_page_num <= 1),
            on_click=_cb_set_page,
            args=(page_state_key, max(1, current_page_num - 1)),
            use_container_width=True,
        )
    with t2:
        sel_key = f"{key_prefix}_pagesel_{doc_id}"
        selected_page = st.selectbox(
            "Page",
            options=list(range(1, total_pages + 1)),
            index=current_page_num - 1,
            format_func=lambda p: f"Page {p} of {total_pages}",
            label_visibility="collapsed",
            key=sel_key,
        )
        if selected_page != current_page_num:
            st.session_state[page_state_key] = selected_page
            st.rerun()
    with t3:
        st.button(
            "Next",
            key=f"{key_prefix}_next_{doc_id}",
            disabled=(current_page_num >= total_pages),
            on_click=_cb_set_page,
            args=(page_state_key, min(total_pages, current_page_num + 1)),
            use_container_width=True,
        )

    page_obj = pages[current_page_num - 1]
    _viewer_controls_and_image_fragment(
        doc_id=doc_id,
        current_page_num=current_page_num,
        page_obj=page_obj,
        key_prefix=key_prefix,
        allow_crop=allow_crop,
        live_preprocess_options=live_preprocess_options,
    )

    rot_val = int(st.session_state.get(f"doc_rot_{doc_id}_{current_page_num}", 0)) % 360
    crop_val = tuple(st.session_state.get(f"doc_crop_{doc_id}_{current_page_num}", (0, 0, 100, 100)))
    return current_page_num, {
        "rotation_deg": rot_val,
        "crop_box": crop_val,
    }
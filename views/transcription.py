"""Page 3 — Transcription Editor: Side-by-side document viewer, editable text, extracted fields, and correction history."""

from __future__ import annotations

import difflib
import json

import streamlit as st

from components.document_viewer import render_document_viewer
from components.status_badge import render_category_badge_html, render_status_badge_html
from database.repository import (
    get_all_settings,
    get_correction_history,
    get_document,
    get_document_pages,
    list_documents,
    save_page_correction,
    update_document,
)
from ocr.field_extractor import extract_structured_fields
from services.document_service import build_document_export


def render_transcription_page(search_query: str = "") -> None:
    """Render Page 3 — Side-by-Side Transcription Editor."""
    settings = get_all_settings()
    docs, _ = list_documents(search_query=search_query)

    if not docs:
        st.markdown(
            """
            <div class="lekhivra-empty-state">
                <div style="font-size:15px;font-weight:600;color:#172B4D;">No documents available for transcription</div>
                <div style="font-size:13px;color:#52657D;margin-top:4px;">
                    Upload and recognize a document in the Workspace first, or load the sample documents from Overview.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Go to Document Workspace", key="tr_empty_ws", type="primary"):
            st.session_state.active_page = "Workspace"
            st.rerun()
        return

    doc_map = {d.id: d for d in docs}
    selected_id = st.session_state.get("selected_doc_id")
    if selected_id not in doc_map:
        selected_id = docs[0].id
        st.session_state.selected_doc_id = selected_id

    # Document selector + Top Header Bar (Document name, Status, Save Changes, Export)
    with st.container(border=True):
        h1, h2, h3, h4 = st.columns([2.2, 1.0, 1.05, 1.15], vertical_alignment="center")
        with h1:
            chosen_id = st.selectbox(
                "Document",
                options=list(doc_map.keys()),
                index=list(doc_map.keys()).index(selected_id),
                format_func=lambda did: f"{doc_map[did].filename} ({doc_map[did].page_count} pg)",
                key="tr_doc_select",
                label_visibility="collapsed",
            )
            if chosen_id != selected_id:
                st.session_state.selected_doc_id = chosen_id
                st.rerun()
            doc = get_document(chosen_id)
            if doc:
                st.markdown(
                    f'<div style="display:flex;gap:8px;align-items:center;margin-top:4px;flex-wrap:wrap;">'
                    f'<span style="font-size:13px;font-weight:600;color:#172B4D;">{doc.filename}</span>'
                    f'{render_category_badge_html(doc.category)}'
                    f"</div>",
                    unsafe_allow_html=True,
                )
        if doc is None:
            st.error("Selected document could not be loaded.")
            return

        with h2:
            st.markdown(render_status_badge_html(doc.status), unsafe_allow_html=True)

        pages = get_document_pages(doc.id)
        active_page_num = st.session_state.get(f"tr_page_{doc.id}", 1)
        active_page_num = max(1, min(len(pages) if pages else 1, active_page_num))

        with h3:
            save_header_clicked = st.button(
                "Save Changes",
                key="tr_header_save",
                type="primary",
                disabled=(doc.status == "Waiting"),
                use_container_width=True,
            )

        with h4:
            with st.popover("Export", use_container_width=True):
                fmt_list = ["TXT", "JSON", "CSV", "MD", "PDF"]
                default_fmt = settings.get("default_export_format", "TXT")
                fmt_idx = fmt_list.index(default_fmt) if default_fmt in fmt_list else 0
                export_fmt = st.selectbox("Format", options=fmt_list, index=fmt_idx, key="tr_exp_fmt")
                inc_orig = st.checkbox("Include original AI output", value=(settings.get("export_include_original", "true") == "true"), key="tr_exp_orig")
                inc_corr = st.checkbox("Include corrected text", value=(settings.get("export_include_corrected", "true") == "true"), key="tr_exp_corr")
                inc_fields = st.checkbox("Include extracted fields", value=(settings.get("export_include_fields", "true") == "true"), key="tr_exp_fields")
                exp_bytes, exp_name, exp_mime = build_document_export(
                    doc,
                    export_format=export_fmt,
                    include_original=inc_orig,
                    include_corrected=inc_corr,
                    include_fields=inc_fields,
                )
                st.download_button(
                    f"Download {export_fmt}",
                    data=exp_bytes,
                    file_name=exp_name,
                    mime=exp_mime,
                    key="tr_exp_dl_btn",
                    type="primary",
                    use_container_width=True,
                )

    if doc.status == "Waiting":
        st.info("This document has not been recognized yet. Open it in Workspace to run OCR.")
        if st.button("Open in Workspace", key="tr_go_ws_unproc", type="primary"):
            st.session_state.active_page = "Workspace"
            st.rerun()
        return

    # Side-by-side Document Viewer & Transcription Editor
    col_img, col_txt = st.columns([1.05, 1.15], gap="medium")

    with col_img:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Original Document</div>', unsafe_allow_html=True)
            current_page_num, _ = render_document_viewer(
                doc_id=doc.id,
                pages=pages,
                key_prefix="tr",
                allow_crop=False,
            )

    current_page_obj = pages[current_page_num - 1] if pages and current_page_num <= len(pages) else None
    ai_page_text = current_page_obj.ai_text if current_page_obj else doc.ai_text
    corrected_page_text = (
        current_page_obj.corrected_text
        if current_page_obj and current_page_obj.corrected_text
        else ai_page_text
    )

    with col_txt:
        with st.container(border=True):
            st.markdown(
                f'<div class="lekhivra-section-heading" style="margin-bottom:8px;">Recognised Transcription — Page {current_page_num}</div>',
                unsafe_allow_html=True,
            )

            tab_edit, tab_ai, tab_compare = st.tabs(["Corrected Transcription", "Original AI Output", "Compare AI vs Corrected"])

            editor_key = f"tr_editor_{doc.id}_{current_page_num}"
            with tab_edit:
                edited_text = st.text_area(
                    "Edit recognized text",
                    value=corrected_page_text,
                    height=370,
                    key=editor_key,
                    help="Edit paragraphs directly. Click Save Correction to persist changes and update extracted fields.",
                )
                b_save, b_reset = st.columns([1.2, 1])
                with b_save:
                    save_inline_clicked = st.button("Save Correction", key=f"tr_save_inline_{doc.id}_{current_page_num}", type="primary", use_container_width=True)
                with b_reset:
                    if st.button("Reset to AI Output", key=f"tr_reset_ai_{doc.id}_{current_page_num}", use_container_width=True):
                        if current_page_obj and edited_text != ai_page_text:
                            save_page_correction(
                                doc.id,
                                current_page_num,
                                ai_page_text,
                                editor_name=settings.get("user_name", "User"),
                            )
                            st.session_state[editor_key] = ai_page_text
                            st.toast("Reverted page text to original AI output.")
                            st.rerun()

            with tab_ai:
                st.text_area(
                    "Original AI Output (Read-only)",
                    value=ai_page_text or "(No text detected on this page)",
                    height=370,
                    disabled=True,
                    key=f"tr_readonly_ai_{doc.id}_{current_page_num}",
                )

            with tab_compare:
                if (ai_page_text or "").strip() == (edited_text or "").strip():
                    st.info("No differences between the original AI output and the current transcription on this page.")
                else:
                    diff_lines = list(
                        difflib.unified_diff(
                            (ai_page_text or "").splitlines(),
                            (edited_text or "").splitlines(),
                            fromfile="Original AI Output",
                            tofile="Corrected Transcription",
                            lineterm="",
                        )
                    )
                    st.code("\n".join(diff_lines) if diff_lines else "No line differences.", language="diff")

    # Handle Save action from either top header or inline button
    if save_header_clicked or save_inline_clicked:
        ok, msg = save_page_correction(
            document_id=doc.id,
            page_number=current_page_num,
            updated_text=edited_text,
            editor_name=settings.get("user_name", "User"),
        )
        if ok:
            refreshed = get_document(doc.id)
            if refreshed:
                new_fields = extract_structured_fields(refreshed.corrected_text or refreshed.ai_text)
                update_document(doc.id, extracted_fields_json=json.dumps(new_fields))
            st.toast("Transcription correction saved and indexed.", icon="✅")
            st.rerun()
        else:
            st.info(msg)

    # Bottom Section: Structured Extracted Fields & Correction History
    f_col, h_col = st.columns([1.0, 1.2], gap="medium")

    with f_col:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Structured Extracted Fields</div>', unsafe_allow_html=True)
            try:
                fields = json.loads(doc.extracted_fields_json or "{}")
            except json.JSONDecodeError:
                fields = {}
            if not fields:
                fields = extract_structured_fields(doc.corrected_text or doc.ai_text)

            rows_html = ""
            for field_name in ("Name", "Date", "Phone", "Email"):
                val = fields.get(field_name, "Not detected") or "Not detected"
                val_color = "#172B4D" if val != "Not detected" else "#8292A6"
                val_style = "font-weight:600;" if val != "Not detected" else "font-style:italic;"
                rows_html += (
                    f'<tr>'
                    f'<td style="padding:8px 10px;border-bottom:1px solid #EEF3F8;font-weight:600;color:#52657D;width:32%;">{field_name}</td>'
                    f'<td style="padding:8px 10px;border-bottom:1px solid #EEF3F8;color:{val_color};{val_style}">{val}</td>'
                    f'</tr>'
                )
            st.markdown(
                f'<table style="width:100%;border-collapse:collapse;font-size:13.5px;">'
                f'<thead><tr>'
                f'<th style="text-align:left;padding:6px 10px;border-bottom:1px solid #DFE8F1;color:#52657D;font-size:12px;">Field</th>'
                f'<th style="text-align:left;padding:6px 10px;border-bottom:1px solid #DFE8F1;color:#52657D;font-size:12px;">Extracted value</th>'
                f'</tr></thead><tbody>{rows_html}</tbody></table>',
                unsafe_allow_html=True,
            )

    with h_col:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Correction History</div>', unsafe_allow_html=True)
            history = get_correction_history(doc.id, page_number=current_page_num)
            if not history:
                st.caption("No manual edits recorded for this page yet. Saving an edit will log a revision here.")
            else:
                for entry in history[:6]:
                    ts = entry.created_at.strftime("%b %d, %Y %H:%M:%S") if entry.created_at else ""
                    with st.expander(f"Page {entry.page_number} • {ts} ({entry.editor_name})", expanded=False):
                        c_prev, c_upd = st.columns(2)
                        with c_prev:
                            st.caption("Previous Text")
                            st.code(entry.previous_text or "(Empty)", language=None)
                        with c_upd:
                            st.caption("Updated Text")
                            st.code(entry.updated_text or "(Empty)", language=None)

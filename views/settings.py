"""Page 7 — Settings: Recognition, Storage, Export, Application preferences, and Data Management."""

from __future__ import annotations

import shutil
from pathlib import Path

import streamlit as st

from config.settings import DB_PATH, PREPROCESSING_PRESETS, STORAGE_DIR
from database.repository import (
    add_notification,
    clear_processing_history,
    delete_all_documents,
    get_all_settings,
    save_settings,
)
from ocr.engine import get_available_engines, get_engine_diagnostics, get_language_options
from ocr.trocr_engine import load_trocr_model
from services.analytics_service import compute_dashboard_kpis, get_storage_usage_stats


def render_settings_page(search_query: str = "") -> None:
    """Render Page 7 — Settings."""
    settings = get_all_settings()
    diag = get_engine_diagnostics()
    engines = get_available_engines()
    lang_options = get_language_options()
    storage_stats = get_storage_usage_stats(STORAGE_DIR)
    kpis = compute_dashboard_kpis()

    col_left, col_right = st.columns(2, gap="medium")

    with col_left:
        # Recognition Settings
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Recognition Settings</div>', unsafe_allow_html=True)
            def_eng = settings.get("default_ocr_engine", engines[0])
            rec_engine = st.selectbox(
                "Default OCR Engine",
                options=engines,
                index=engines.index(def_eng) if def_eng in engines else 0,
                key="set_ocr_engine",
            )
            rec_mode = st.selectbox(
                "Default Recognition Mode",
                options=["Handwriting Recognition", "Printed Text OCR"],
                index=0 if settings.get("default_recognition_mode") == "Handwriting Recognition" else 1,
                key="set_rec_mode",
            )
            preset_names = list(PREPROCESSING_PRESETS.keys())
            cur_preset = settings.get("default_preset", "Handwritten Notes")
            def_preset = st.selectbox(
                "Default Preprocessing Preset",
                options=preset_names,
                index=preset_names.index(cur_preset) if cur_preset in preset_names else 0,
                key="set_def_preset",
            )
            if lang_options:
                codes = list(lang_options.keys())
                cur_lang = settings.get("default_language", codes[0])
                def_lang = st.selectbox(
                    "Default Installed Language",
                    options=codes,
                    index=codes.index(cur_lang) if cur_lang in codes else 0,
                    format_func=lambda c: lang_options[c],
                    key="set_def_lang",
                )
            else:
                def_lang = "eng"

            st.markdown("**Model Configuration & Supported Languages**")
            st.caption(
                f"Tesseract OCR: **{'Available' if diag['tesseract_available'] else 'Not Found'}** • "
                f"Version: **{diag['version']}** • "
                f"Binary: `{diag['binary_path']}`"
            )
            trocr_state = (
                "Cached locally"
                if diag.get("trocr_cached")
                else ("Ready (downloads on first use)" if diag.get("trocr_available") else "PyTorch/Transformers missing")
            )
            st.caption(f"Handwriting AI (TrOCR): **{trocr_state}** • Model: `{diag.get('trocr_model_id')}`")
            if diag.get("trocr_available") and not diag.get("trocr_cached"):
                if st.button("Download / Cache TrOCR Handwriting Model", key="set_cache_trocr"):
                    with st.spinner("Downloading microsoft/trocr-base-handwritten..."):
                        load_trocr_model(str(diag.get("trocr_model_id")))
                    st.success("TrOCR handwriting model cached locally.")
                    st.rerun()
            installed_str = ", ".join(diag["languages"]) if diag["languages"] else "None"
            st.caption(f"Detected tessdata languages: `{installed_str}` (Add `.traineddata` files such as `tam.traineddata` to Tesseract's `tessdata` folder to enable additional languages.)")

        # Storage Settings
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Storage Settings</div>', unsafe_allow_html=True)
            st.text_input("Active Storage Directory", value=str(STORAGE_DIR), disabled=True, key="set_storage_dir")
            max_mb = st.number_input(
                "Upload Size Limit (MB)",
                min_value=1,
                max_value=100,
                value=int(settings.get("max_upload_mb", "20")),
                key="set_max_mb",
            )
            retention_days = st.number_input(
                "Document Retention Preference (Days)",
                min_value=7,
                max_value=3650,
                value=int(settings.get("retention_days", "90")),
                key="set_retention_days",
            )
            st.caption(
                f"Current storage usage: **{storage_stats['total_mb']:.2f} MB** across **{storage_stats['file_count']}** stored file(s)."
            )

    with col_right:
        # Export Settings
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Export Settings</div>', unsafe_allow_html=True)
            fmt_list = ["TXT", "JSON", "CSV", "MD", "PDF"]
            cur_fmt = settings.get("default_export_format", "TXT")
            def_fmt = st.selectbox(
                "Default Export Format",
                options=fmt_list,
                index=fmt_list.index(cur_fmt) if cur_fmt in fmt_list else 0,
                key="set_def_fmt",
            )
            inc_orig = st.checkbox(
                "Include original AI output",
                value=(settings.get("export_include_original", "true") == "true"),
                key="set_inc_orig",
            )
            inc_corr = st.checkbox(
                "Include corrected text",
                value=(settings.get("export_include_corrected", "true") == "true"),
                key="set_inc_corr",
            )
            inc_fields = st.checkbox(
                "Include extracted fields",
                value=(settings.get("export_include_fields", "true") == "true"),
                key="set_inc_fields",
            )

        # Application Settings
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Application Settings</div>', unsafe_allow_html=True)
            theme_pref = st.selectbox(
                "Theme Preference",
                options=["Light (LEKHIVRA Classic)"],
                key="set_theme_pref",
            )
            ui_lang = st.selectbox(
                "Interface Language",
                options=["English"],
                key="set_ui_lang",
            )
            u1, u2 = st.columns([2, 1])
            with u1:
                user_name = st.text_input("Profile Name", value=settings.get("user_name", "Raguram"), key="set_user_name")
            with u2:
                user_initials = st.text_input("Initials", value=settings.get("user_initials", "RG"), max_chars=2, key="set_user_init")
            user_role = st.text_input("Role / Descriptor", value=settings.get("user_role", "AI/DS Researcher"), key="set_user_role")

        if st.button("Save All Settings", key="set_save_all", type="primary", use_container_width=True):
            save_settings(
                {
                    "default_ocr_engine": rec_engine,
                    "default_recognition_mode": rec_mode,
                    "default_preset": def_preset,
                    "default_language": def_lang,
                    "max_upload_mb": str(int(max_mb)),
                    "retention_days": str(int(retention_days)),
                    "default_export_format": def_fmt,
                    "export_include_original": "true" if inc_orig else "false",
                    "export_include_corrected": "true" if inc_corr else "false",
                    "export_include_fields": "true" if inc_fields else "false",
                    "theme_preference": theme_pref,
                    "interface_language": ui_lang,
                    "user_name": user_name.strip() or "User",
                    "user_initials": (user_initials.strip() or "US").upper(),
                    "user_role": user_role.strip() or "Analyst",
                }
            )
            add_notification("Settings Updated", "Application preferences were saved.", level="success")
            st.success("Settings saved successfully.")
            st.rerun()

    # Data Management (Confirmation required before destructive operations)
    with st.container(border=True):
        st.markdown('<div class="lekhivra-section-heading" style="margin-bottom:8px;">Data Management</div>', unsafe_allow_html=True)
        db_size_kb = round(DB_PATH.stat().st_size / 1024, 1) if DB_PATH.exists() else 0.0
        st.caption(
            f"SQLite Database: `{DB_PATH}` ({db_size_kb} KB) • "
            f"{kpis['total_documents']} document(s) • {kpis['manual_correction_events']} correction event(s)"
        )

        d1, d2 = st.columns(2, gap="medium")
        with d1:
            confirm_hist = st.checkbox(
                "Confirm clearing batch history, notifications, and correction logs",
                key="set_confirm_clear_hist",
            )
            if st.button("Clear Processing History", key="set_clear_hist_btn", disabled=not confirm_hist, use_container_width=True):
                res = clear_processing_history()
                st.success(
                    f"Cleared {res['corrections_cleared']} correction logs, "
                    f"{res['batch_items_cleared']} batch items, and {res['notifications_cleared']} notifications."
                )
                st.rerun()

        with d2:
            confirm_docs = st.checkbox(
                "Confirm permanently deleting all stored documents and files",
                key="set_confirm_del_docs",
            )
            if st.button("Delete Stored Documents", key="set_del_docs_btn", disabled=not confirm_docs, use_container_width=True):
                paths = delete_all_documents()
                for p_str in paths:
                    p = Path(p_str)
                    if p.exists() and p.is_file():
                        try:
                            p.unlink()
                        except OSError:
                            pass
                for sub in ("uploads", "pages", "processed", "thumbnails", "exports"):
                    sub_dir = STORAGE_DIR / sub
                    if sub_dir.exists():
                        for child in sub_dir.iterdir():
                            if child.is_dir():
                                shutil.rmtree(child, ignore_errors=True)
                            elif child.is_file():
                                child.unlink(missing_ok=True)
                st.session_state.pop("selected_doc_id", None)
                st.success("All stored documents and artifacts have been deleted.")
                st.rerun()

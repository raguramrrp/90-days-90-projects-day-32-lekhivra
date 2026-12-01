"""Unified local OCR engine router supporting TrOCR (handwriting) and Tesseract (printed/multilingual)."""

from __future__ import annotations

import os
import shutil
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

import pytesseract
from PIL import Image

from config.settings import TESSERACT_CMD, TROCR_BASE_MODEL_ID, TROCR_MODEL_ID
from ocr.trocr_engine import (
    is_trocr_available,
    is_trocr_cached_locally,
    recognize_handwriting_trocr,
)

ENGINE_AUTO = "Auto (Fast Handwriting AI + Printed OCR)"
ENGINE_TROCR_FAST = "Handwriting AI (Fast)"
ENGINE_TROCR_ACCURATE = "Handwriting AI (High Accuracy)"
ENGINE_TESSERACT = "Printed OCR (Tesseract)"

LANGUAGE_DISPLAY_NAMES = {
    "eng": "English (eng)",
    "tam": "Tamil (tam)",
    "hin": "Hindi (hin)",
    "fra": "French (fra)",
    "deu": "German (deu)",
    "spa": "Spanish (spa)",
    "ara": "Arabic (ara)",
    "mal": "Malayalam (mal)",
    "tel": "Telugu (tel)",
    "kan": "Kannada (kan)",
}


@dataclass
class OCRPageResult:
    """Result returned by running OCR on a single page image."""

    text: str
    duration_sec: float
    engine_name: str
    language: str
    applied_rotation_deg: int = 0
    warning: Optional[str] = None


@lru_cache(maxsize=1)
def resolve_tesseract_binary() -> Optional[str]:
    """Find a valid Tesseract executable path from config, PATH, or Windows defaults."""
    candidates: list[str] = []
    if TESSERACT_CMD:
        candidates.append(TESSERACT_CMD)
    env_cmd = os.getenv("TESSERACT_CMD", "").strip()
    if env_cmd:
        candidates.append(env_cmd)
    which_cmd = shutil.which("tesseract")
    if which_cmd:
        candidates.append(which_cmd)
    candidates.extend(
        [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]
    )
    for path_str in candidates:
        if path_str and Path(path_str).exists():
            pytesseract.pytesseract.tesseract_cmd = path_str
            return path_str
    return None


@lru_cache(maxsize=1)
def _get_tesseract_languages_cached() -> tuple[str, ...]:
    binary = resolve_tesseract_binary()
    if not binary:
        return ()
    try:
        raw = pytesseract.get_languages(config="")
        return tuple(lang for lang in raw if lang not in {"osd", "equ"})
    except Exception:
        return ("eng",)


@lru_cache(maxsize=1)
def _get_tesseract_version_cached() -> str:
    binary = resolve_tesseract_binary()
    if not binary:
        return "Unavailable"
    try:
        return str(pytesseract.get_tesseract_version())
    except Exception:
        return "Detected"


def get_installed_languages() -> list[str]:
    """Return languages actually installed in the local Tesseract runtime (excluding osd)."""
    langs: set[str] = set(_get_tesseract_languages_cached())
    if is_trocr_available():
        langs.add("eng")
    return sorted(langs)


def get_language_options() -> dict[str, str]:
    """Return mapping of language code -> human-readable label for installed languages only."""
    installed = get_installed_languages()
    if not installed:
        return {}
    return {code: LANGUAGE_DISPLAY_NAMES.get(code, f"{code.upper()} ({code})") for code in installed}


def get_available_engines() -> list[str]:
    """Return actually available OCR engine options."""
    engines: list[str] = []
    trocr_ok = is_trocr_available()
    tess_ok = bool(resolve_tesseract_binary())
    if trocr_ok and tess_ok:
        engines.append(ENGINE_AUTO)
    if trocr_ok:
        engines.extend([ENGINE_TROCR_FAST, ENGINE_TROCR_ACCURATE])
    if tess_ok:
        engines.append(ENGINE_TESSERACT)
    return engines or [ENGINE_TESSERACT]


def should_use_trocr(ocr_engine: str, recognition_mode: str, language: str) -> bool:
    """Decide whether a page should be decoded with TrOCR or Tesseract."""
    if not is_trocr_available():
        return False
    if ocr_engine in (ENGINE_TROCR_FAST, ENGINE_TROCR_ACCURATE, "TrOCR Handwriting (Local AI)"):
        return True
    if ocr_engine in (ENGINE_AUTO, "Auto (TrOCR Handwriting + Tesseract Printed)") and recognition_mode == "Handwriting Recognition" and language == "eng":
        return True
    return False


def _select_trocr_model(ocr_engine: str) -> str:
    if ocr_engine == ENGINE_TROCR_FAST:
        return TROCR_MODEL_ID
    return TROCR_BASE_MODEL_ID


@lru_cache(maxsize=1)
def get_engine_diagnostics() -> dict[str, object]:
    """Inspect Tesseract and TrOCR availability, versions, and supported languages."""
    binary = resolve_tesseract_binary()
    langs = get_installed_languages()
    version = _get_tesseract_version_cached()

    trocr_ok = is_trocr_available()
    trocr_cached = is_trocr_cached_locally(TROCR_BASE_MODEL_ID) if trocr_ok else False

    return {
        "available": bool(binary) or trocr_ok,
        "tesseract_available": bool(binary),
        "binary_path": binary or "Not found",
        "version": version,
        "languages": langs,
        "trocr_available": trocr_ok,
        "trocr_cached": trocr_cached,
        "trocr_model_id": TROCR_BASE_MODEL_ID,
    }


def recognize_page_image(
    image: Image.Image,
    recognition_mode: str = "Handwriting Recognition",
    language: str = "eng",
    ocr_engine: str = ENGINE_AUTO,
    trocr_image: Optional[Image.Image] = None,
    auto_orient: bool = True,
    progress_callback=None,
) -> OCRPageResult:
    """
    Run local OCR on a page image.

    - For Handwriting Recognition (English) with Auto/TrOCR: uses OpenCV illumination-normalized
      line segmentation + Microsoft TrOCR (trocr-base for accuracy, trocr-small for fast mode).
    - For Printed Text OCR or non-English Tesseract languages: uses Tesseract v5 LSTM.
    """
    if should_use_trocr(ocr_engine, recognition_mode, language):
        target_img = trocr_image if trocr_image is not None else image
        selected_model = _select_trocr_model(ocr_engine)
        trocr_res = recognize_handwriting_trocr(
            target_img,
            model_id=selected_model,
            auto_orient=auto_orient,
            progress_callback=progress_callback,
        )
        return OCRPageResult(
            text=trocr_res.text,
            duration_sec=trocr_res.duration_sec,
            engine_name=ocr_engine,
            language="eng",
            applied_rotation_deg=trocr_res.applied_rotation_deg,
            warning=trocr_res.warning,
        )

    binary = resolve_tesseract_binary()
    if not binary:
        raise RuntimeError(
            "Tesseract OCR executable was not found. Install Tesseract OCR or use TrOCR Handwriting mode."
        )

    installed = get_installed_languages()
    if language not in installed:
        if "eng" in installed:
            raise ValueError(
                f"Language '{language}' is not installed in Tesseract tessdata. Available: {', '.join(installed)}."
            )
        raise ValueError("No Tesseract language models are installed.")

    psm = 6 if recognition_mode == "Handwriting Recognition" else 3
    config = f"--oem 1 --psm {psm}"

    started = time.perf_counter()
    raw_text = pytesseract.image_to_string(image, lang=language, config=config)
    elapsed = round(time.perf_counter() - started, 3)

    cleaned_lines = [line.rstrip() for line in raw_text.splitlines()]
    cleaned_text = "\n".join(cleaned_lines).strip()

    warning = None
    if not cleaned_text:
        warning = "No legible text was detected on this page. Try adjusting preprocessing options."

    return OCRPageResult(
        text=cleaned_text,
        duration_sec=elapsed,
        engine_name=ENGINE_TESSERACT,
        language=language,
        warning=warning,
    )

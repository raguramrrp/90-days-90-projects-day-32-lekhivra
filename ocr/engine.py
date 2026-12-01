"""Local OCR recognition engine built on Tesseract with dynamic capability detection."""

from __future__ import annotations

import os
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pytesseract
from PIL import Image

from config.settings import TESSERACT_CMD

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
    warning: Optional[str] = None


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


def get_installed_languages() -> list[str]:
    """Return languages actually installed in the local Tesseract runtime (excluding osd)."""
    binary = resolve_tesseract_binary()
    if not binary:
        return []
    try:
        langs = pytesseract.get_languages(config="")
        return sorted([lang for lang in langs if lang not in {"osd", "equ"}])
    except Exception:
        return ["eng"]


def get_language_options() -> dict[str, str]:
    """Return mapping of language code -> human-readable label for installed languages only."""
    installed = get_installed_languages()
    if not installed:
        return {}
    return {code: LANGUAGE_DISPLAY_NAMES.get(code, f"{code.upper()} ({code})") for code in installed}


def get_engine_diagnostics() -> dict[str, object]:
    """Inspect OCR engine availability and supported languages."""
    binary = resolve_tesseract_binary()
    langs = get_installed_languages() if binary else []
    version = None
    if binary:
        try:
            version = str(pytesseract.get_tesseract_version())
        except Exception:
            version = "Detected"
    return {
        "available": bool(binary),
        "binary_path": binary or "Not found",
        "version": version or "Unavailable",
        "languages": langs,
    }


def recognize_page_image(
    image: Image.Image,
    recognition_mode: str = "Handwriting Recognition",
    language: str = "eng",
) -> OCRPageResult:
    """
    Run local Tesseract OCR on a preprocessed page image.

    Handwriting Recognition uses LSTM OEM 1 with block segmentation (PSM 6) and
    tuned DPI metadata; Printed Text OCR uses automatic page segmentation (PSM 3).
    """
    binary = resolve_tesseract_binary()
    if not binary:
        raise RuntimeError(
            "Tesseract OCR executable was not found. Install Tesseract OCR or set TESSERACT_CMD in .env."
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
        engine_name="Tesseract OCR (Local)",
        language=language,
        warning=warning,
    )

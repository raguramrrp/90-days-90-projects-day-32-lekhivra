"""Central configuration, design tokens, and path settings for LEKHIVRA."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

ASSETS_DIR = BASE_DIR / "assets"
DATA_DIR = BASE_DIR / "data"
SAMPLES_DIR = DATA_DIR / "samples"
STORAGE_DIR = Path(os.getenv("LEKHIVRA_STORAGE_DIR", str(BASE_DIR / "storage")))
if not STORAGE_DIR.is_absolute():
    STORAGE_DIR = BASE_DIR / STORAGE_DIR

UPLOADS_DIR = STORAGE_DIR / "uploads"
PAGES_DIR = STORAGE_DIR / "pages"
PROCESSED_DIR = STORAGE_DIR / "processed"
THUMBNAILS_DIR = STORAGE_DIR / "thumbnails"
EXPORTS_DIR = STORAGE_DIR / "exports"

DB_PATH = Path(os.getenv("LEKHIVRA_DB_PATH", str(STORAGE_DIR / "lekhivra.db")))
if not DB_PATH.is_absolute():
    DB_PATH = BASE_DIR / DB_PATH

DEFAULT_MAX_UPLOAD_MB = int(os.getenv("LEKHIVRA_MAX_UPLOAD_MB", "20"))
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()
TROCR_MODEL_ID = os.getenv("LEKHIVRA_TROCR_MODEL", "microsoft/trocr-base-handwritten").strip()
AUTO_SEED_DEMO = os.getenv("LEKHIVRA_AUTO_SEED_DEMO", "false").strip().lower() == "true"

SUPPORTED_EXTENSIONS = {"jpg", "jpeg", "png", "tif", "tiff", "pdf"}

DOCUMENT_CATEGORIES = [
    "Academic Notes",
    "Forms",
    "Meeting Notes",
    "Reports",
    "Letters",
    "Receipts",
    "General",
]

PREPROCESSING_PRESETS = {
    "Handwritten Notes": {
        "noise_reduction": True,
        "deskew": True,
        "contrast_enhancement": True,
        "thresholding": True,
        "threshold_method": "adaptive",
        "denoise_strength": 7,
    },
    "Printed Document": {
        "noise_reduction": False,
        "deskew": True,
        "contrast_enhancement": False,
        "thresholding": True,
        "threshold_method": "otsu",
        "denoise_strength": 3,
    },
    "Faded Document": {
        "noise_reduction": True,
        "deskew": True,
        "contrast_enhancement": True,
        "thresholding": True,
        "threshold_method": "adaptive",
        "denoise_strength": 5,
    },
    "Low-Light Image": {
        "noise_reduction": True,
        "deskew": True,
        "contrast_enhancement": True,
        "thresholding": True,
        "threshold_method": "adaptive",
        "denoise_strength": 9,
    },
    "Custom": {
        "noise_reduction": True,
        "deskew": True,
        "contrast_enhancement": True,
        "thresholding": False,
        "threshold_method": "adaptive",
        "denoise_strength": 5,
    },
}

# LEKHIVRA Design System Colour Tokens
COLORS = {
    "main_bg": "#F7F9FC",
    "main_surface": "#FFFFFF",
    "secondary_surface": "#F0F5FA",
    "primary_text": "#172B4D",
    "secondary_text": "#52657D",
    "muted_text": "#8292A6",
    "primary_blue": "#174F75",
    "secondary_blue": "#267EAD",
    "light_blue": "#E8F2FC",
    "pale_blue": "#F2F7FD",
    "teal_accent": "#25A58B",
    "light_teal": "#E7F7F3",
    "border": "#DFE8F1",
    "success": "#15966B",
    "warning": "#D58A26",
    "danger": "#D34D4D",
    "info": "#337CC2",
    "light_warning": "#FEF6E7",
    "light_danger": "#FDECEC",
}

NAV_ITEMS = [
    "Overview",
    "Workspace",
    "Transcription",
    "Archive",
    "Batch Processing",
    "Analytics",
    "Settings",
]

DEFAULT_APP_SETTINGS = {
    "default_ocr_engine": "Auto (TrOCR Handwriting + Tesseract Printed)",
    "default_recognition_mode": "Handwriting Recognition",
    "default_preset": "Handwritten Notes",
    "default_language": "eng",
    "storage_dir": str(STORAGE_DIR),
    "max_upload_mb": str(DEFAULT_MAX_UPLOAD_MB),
    "retention_days": "90",
    "default_export_format": "TXT",
    "export_include_original": "true",
    "export_include_corrected": "true",
    "export_include_fields": "true",
    "theme_preference": "Light (LEKHIVRA Classic)",
    "interface_language": "English",
    "user_name": "Raguram",
    "user_initials": "RG",
    "user_role": "AI/DS Researcher",
}


def ensure_storage_dirs() -> None:
    """Create required runtime storage directories safely."""
    for directory in (
        STORAGE_DIR,
        UPLOADS_DIR,
        PAGES_DIR,
        PROCESSED_DIR,
        THUMBNAILS_DIR,
        EXPORTS_DIR,
        SAMPLES_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)

"""Sample real human handwritten documents (IAM Handwriting Database) and demo loader."""

from __future__ import annotations

import random
from datetime import timedelta
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from config.settings import SAMPLES_DIR, ensure_storage_dirs
from database.models import utc_now
from database.repository import add_notification, list_documents, save_page_correction
from ocr.engine import ENGINE_AUTO
from services.document_service import ingest_uploaded_document, process_document_ocr

SAMPLE_DOCUMENTS_SPEC = [
    {
        "filename": "Handwritten_Notes_IAM_01.png",
        "category": "Academic Notes",
        "mode": "Handwriting Recognition",
        "preset": "Handwritten Notes",
        "days_ago": 3,
        "lines": [
            "CHRIS CHARLES, 39, who lives in Stockton-on-Tees, is an accountant.",
            "Become a success with a disc and hey presto! You're a star...",
        ],
        "apply_correction": (
            "CHRIS CHARLES, 39, who lives in Stockton-on-Tees, is an accountant.\n"
            "Become a success with a disc and hey presto! You're a star... Rolly sings with\n"
            "Tolch, as he is known in Tin Pan Alley, likes songs with a month in the title. He wrote\n"
            "\"My September Love,\" the big David Whitfield hit of 1956.\n"
            "He is also a director of a couple of garages. And he finds time as well to be a lyric\n"
            "writer. He writes with Tolchard Evans, composer of \"Lady of Spain\" and other big hits."
        ),
    },
    {
        "filename": "Handwritten_Meeting_IAM_02.jpg",
        "category": "Meeting Notes",
        "mode": "Handwriting Recognition",
        "preset": "Handwritten Notes",
        "days_ago": 2,
        "lines": [
            "Fay Compton stars in No Hiding Place (ITV, 9.35 p.m.).",
            "THREE people will be hypnotised in tonight's Lifeline (BBC, 10.15).",
        ],
        "apply_correction": None,
    },
    {
        "filename": "Handwritten_Essay_IAM_03.png",
        "category": "Letters",
        "mode": "Handwriting Recognition",
        "preset": "Faded Document",
        "days_ago": 1,
        "lines": [
            "McNamara's Band, Greensleeves and English Rose.",
            "They will be asked to comment on the design of everyday articles.",
        ],
        "apply_correction": None,
    },
    {
        "filename": "Handwritten_Manuscript_IAM.pdf",
        "category": "Reports",
        "mode": "Handwriting Recognition",
        "preset": "Handwritten Notes",
        "days_ago": 0,
        "lines": [
            "Handwritten Multi-Page Manuscript (IAM Samples)",
        ],
        "apply_correction": None,
    },
]


def _load_fallback_font(size: int) -> ImageFont.ImageFont:
    for path in (r"C:\Windows\Fonts\segoesc.ttf", r"C:\Windows\Fonts\segoepr.ttf", r"C:\Windows\Fonts\arial.ttf"):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _render_notebook_page(
    lines: list[str],
    out_path: Path,
    seed: int = 42,
    slight_skew: float = 0.0,
    cursive: bool = False,
) -> Path:
    """Fallback synthetic page renderer used only in isolated unit tests or if sample assets are absent."""
    rng = random.Random(seed)
    width, height = 1240, 1520
    img = Image.new("RGB", (width, height), (250, 249, 244))
    draw = ImageDraw.Draw(img)
    for y in range(130, height - 80, 62):
        draw.line([(70, y), (width - 70, y)], fill=(214, 226, 240), width=2)
    draw.line([(135, 60), (135, height - 60)], fill=(235, 185, 185), width=2)
    font = _load_fallback_font(34)
    y_cursor = 88
    for line in lines:
        draw.text((155 + rng.randint(-2, 3), y_cursor + rng.randint(-1, 2)), line, fill=(26, 44, 78), font=font)
        y_cursor += 62
    if slight_skew:
        img = img.rotate(slight_skew, expand=False, fillcolor=(244, 246, 249))
    img = img.filter(ImageFilter.GaussianBlur(radius=0.35))
    ext = out_path.suffix.lower()
    img.save(out_path, format="JPEG" if ext in (".jpg", ".jpeg") else "PNG")
    return out_path


def _render_sample_pdf(lines: list[str], out_path: Path) -> Path:
    """Render a 2-page PDF helper for unit tests or fallback."""
    c = canvas.Canvas(str(out_path), pagesize=letter)
    width, height = letter
    c.setFont("Helvetica-Bold", 15)
    c.drawString(64, height - 72, lines[0])
    c.setFont("Helvetica", 12)
    y = height - 110
    for line in lines[1:]:
        c.drawString(64, y, line)
        y -= 24
    c.showPage()
    c.setFont("Helvetica-Bold", 14)
    c.drawString(64, height - 72, "PAGE 2 - VERIFICATION APPENDIX")
    c.setFont("Helvetica", 12)
    c.drawString(64, height - 110, "Status: Ready for structured field verification.")
    c.save()
    return out_path


def generate_sample_files(samples_dir: Path | None = None, force: bool = False) -> list[dict]:
    """Ensure sample documents exist in data/samples/ (preserving committed real IAM handwritten scans)."""
    ensure_storage_dirs()
    target_dir = samples_dir or SAMPLES_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    generated = []
    for idx, spec in enumerate(SAMPLE_DOCUMENTS_SPEC):
        dest = target_dir / spec["filename"]
        if force or not dest.exists():
            if dest.suffix.lower() == ".pdf":
                _render_sample_pdf(spec["lines"], dest)
            else:
                _render_notebook_page(spec["lines"], dest, seed=100 + idx)
        generated.append({**spec, "path": dest})
    return generated


def load_demo_dataset(db_path: Optional[Path] = None) -> int:
    """
    Load the real human handwritten sample documents and run the local OCR pipeline
    so the user can explore LEKHIVRA immediately using genuine handwriting recognition.
    """
    samples = generate_sample_files()
    existing_docs, _ = list_documents(db_path=db_path)
    existing_names = {d.filename for d in existing_docs}
    now = utc_now()
    loaded_count = 0

    for spec in samples:
        if spec["filename"] in existing_names:
            continue
        file_path: Path = spec["path"]
        ts = now - timedelta(days=spec["days_ago"], hours=2)
        doc = ingest_uploaded_document(
            filename=spec["filename"],
            file_bytes=file_path.read_bytes(),
            category=spec["category"],
            ocr_engine=ENGINE_AUTO,
            recognition_mode=spec["mode"],
            language="eng",
            preprocessing_preset=spec["preset"],
            uploaded_at=ts,
            db_path=db_path,
        )
        process_document_ocr(
            doc.id,
            ocr_engine=ENGINE_AUTO,
            recognition_mode=spec["mode"],
            language="eng",
            preprocessing_preset=spec["preset"],
            processed_at=ts + timedelta(seconds=2),
            db_path=db_path,
        )
        if spec.get("apply_correction"):
            save_page_correction(
                doc.id,
                page_number=1,
                updated_text=spec["apply_correction"],
                editor_name="Demo Reviewer",
                db_path=db_path,
            )
        loaded_count += 1

    if loaded_count:
        add_notification(
            title="Demo Documents Loaded",
            message=f"Processed {loaded_count} handwritten sample document(s) through TrOCR.",
            level="success",
            db_path=db_path,
        )
    return loaded_count

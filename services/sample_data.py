"""Reproducible sample handwritten-style document generator and optional demo loader."""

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
from services.document_service import ingest_uploaded_document, process_document_ocr

SAMPLE_DOCUMENTS_SPEC = [
    {
        "filename": "Lecture_Notes_AI_Systems.png",
        "category": "Academic Notes",
        "mode": "Handwriting Recognition",
        "preset": "Handwritten Notes",
        "days_ago": 3,
        "lines": [
            "CS402 - Applied Machine Learning Notes",
            "Author: Ananya Krishnan",
            "Date: 18/11/2026",
            "",
            "1. Optical Character Recognition Pipeline:",
            "   - Image denoising and adaptive thresholding",
            "   - Skew angle estimation using contour geometry",
            "   - Line segmentation before LSTM decoding",
            "",
            "Contact: ananya.k@university.edu | +91 98401 22410",
        ],
        "apply_correction": (
            "CS402 - Applied Machine Learning Notes\n"
            "Author: Ananya Krishnan\n"
            "Date: 18/11/2026\n\n"
            "1. Optical Character Recognition Pipeline:\n"
            "   - Image denoising and adaptive thresholding\n"
            "   - Skew angle estimation using contour geometry\n"
            "   - Line segmentation before LSTM decoding\n\n"
            "Contact: ananya.k@university.edu | +91 98401 22410"
        ),
    },
    {
        "filename": "Intake_Registration_Form.png",
        "category": "Forms",
        "mode": "Handwriting Recognition",
        "preset": "Handwritten Notes",
        "days_ago": 2,
        "lines": [
            "COMMUNITY ARCHIVE INTAKE FORM",
            "Applicant Name: Karthik Subramanian",
            "Date: 24-11-2026",
            "Phone: +91 94431 77820",
            "Email: karthik.subramanian@example.org",
            "",
            "Document Type: Historical Parish Register",
            "Condition: Slight edge fading, legible ink",
            "Requested Action: Digitize and index metadata.",
        ],
        "apply_correction": None,
    },
    {
        "filename": "Sprint_Review_Minutes.jpg",
        "category": "Meeting Notes",
        "mode": "Handwriting Recognition",
        "preset": "Faded Document",
        "days_ago": 1,
        "lines": [
            "Product Engineering Weekly Sync",
            "Prepared By: Meera Nair",
            "Date: Nov 28, 2026",
            "Email: meera.nair@lekhivra.io",
            "Phone: 044-2451-8890",
            "",
            "Action Items:",
            "- Verify PDF multi-page rasterization speed",
            "- Finalize side-by-side transcription diff view",
            "- Export structured CSV and JSON summaries",
        ],
        "apply_correction": None,
    },
    {
        "filename": "Field_Inspection_Summary.pdf",
        "category": "Reports",
        "mode": "Printed Text OCR",
        "preset": "Printed Document",
        "days_ago": 0,
        "lines": [
            "QUARTERLY ARCHIVE DIGITIZATION REPORT",
            "Prepared By: Vikramaditya Rao",
            "Date: 2026-11-30",
            "Email: vikram.rao@civicarchive.org",
            "Phone: +91 98201 55312",
            "",
            "Summary:",
            "All scanned folders from Regional Wing B were",
            "preprocessed with deskew and CLAHE contrast filters.",
            "Batch export verified for archival compliance.",
        ],
        "apply_correction": None,
    },
]


def _load_handwriting_or_clean_font(size: int, cursive: bool = False) -> ImageFont.ImageFont:
    """Pick a realistic cursive or print handwriting font available on Windows."""
    if cursive:
        candidates = [
            r"C:\Windows\Fonts\segoesc.ttf",   # Segoe Script (cursive handwriting)
            r"C:\Windows\Fonts\segoepr.ttf",
            r"C:\Windows\Fonts\calibri.ttf",
        ]
    else:
        candidates = [
            r"C:\Windows\Fonts\segoepr.ttf",   # Segoe Print
            r"C:\Windows\Fonts\segoesc.ttf",
            r"C:\Windows\Fonts\calibri.ttf",
        ]
    for path in candidates:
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
    """Render a realistic ruled-notebook image with subtle paper texture and fountain-pen ink."""
    rng = random.Random(seed)
    width, height = 1240, 1520
    # Warm off-white paper
    img = Image.new("RGB", (width, height), (250, 249, 244))
    draw = ImageDraw.Draw(img)

    # Ruled lines and left margin
    for y in range(130, height - 80, 62):
        draw.line([(70, y), (width - 70, y)], fill=(214, 226, 240), width=2)
    draw.line([(135, 60), (135, height - 60)], fill=(235, 185, 185), width=2)

    font = _load_handwriting_or_clean_font(34 if cursive else 34, cursive=cursive)
    y_cursor = 88
    for line in lines:
        jitter_x = rng.randint(-3, 4)
        jitter_y = rng.randint(-2, 2)
        ink_color = (26, 44, 78)  # Fountain-pen navy ink
        draw.text((155 + jitter_x, y_cursor + jitter_y), line, fill=ink_color, font=font)
        y_cursor += 62

    if slight_skew:
        img = img.rotate(slight_skew, expand=False, fillcolor=(244, 246, 249))

    img = img.filter(ImageFilter.GaussianBlur(radius=0.35))
    ext = out_path.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        img.save(out_path, format="JPEG", quality=92)
    else:
        img.save(out_path, format="PNG")
    return out_path


def _render_sample_pdf(lines: list[str], out_path: Path) -> Path:
    """Render a clean 2-page PDF sample document for multi-page OCR testing."""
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
    appendix_lines = [
        "Batch Reference: BATCH-2026-Q4",
        "Inspector: Vikramaditya Rao",
        "Archive Retention: 90 Days Standard",
        "Status: Ready for structured field verification.",
    ]
    y = height - 110
    for line in appendix_lines:
        c.drawString(64, y, line)
        y -= 24
    c.save()
    return out_path


def generate_sample_files(samples_dir: Path | None = None, force: bool = False) -> list[dict]:
    """Ensure sample handwritten/printed files exist in data/samples/."""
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
                skew = 1.2 if idx == 2 else (-0.8 if idx == 0 else 0.0)
                use_cursive = idx in (1, 2)
                _render_notebook_page(spec["lines"], dest, seed=100 + idx, slight_skew=skew, cursive=use_cursive)
        generated.append({**spec, "path": dest})
    return generated


def load_demo_dataset(db_path: Optional[Path] = None) -> int:
    """
    Generate sample files and run the real OCR pipeline on them so the user
    can explore LEKHIVRA immediately using genuine OCR results.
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
            recognition_mode=spec["mode"],
            language="eng",
            preprocessing_preset=spec["preset"],
            uploaded_at=ts,
            db_path=db_path,
        )
        process_document_ocr(
            doc.id,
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
            message=f"Processed {loaded_count} sample document(s) through the local OCR pipeline.",
            level="success",
            db_path=db_path,
        )
    return loaded_count

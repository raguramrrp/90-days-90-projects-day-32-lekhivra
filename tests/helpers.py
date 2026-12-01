"""Synthetic image and PDF fixtures used exclusively by automated tests."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def render_test_note_image(lines: list[str], out_path: Path) -> Path:
    """Create a clean text image fixture in tmp_path for OCR unit tests."""
    img = Image.new("RGB", (1100, 900), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    font = None
    for path in (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf"):
        if Path(path).exists():
            try:
                font = ImageFont.truetype(path, size=32)
                break
            except OSError:
                continue
    if font is None:
        font = ImageFont.load_default()
    y = 70
    for line in lines:
        draw.text((70, y), line, fill=(20, 20, 20), font=font)
        y += 54
    img.save(out_path, format="PNG")
    return out_path


def render_test_pdf(lines: list[str], out_path: Path) -> Path:
    """Create a 2-page PDF fixture in tmp_path for PDF rasterization & OCR tests."""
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

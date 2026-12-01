"""Document loading, PDF rasterization, and thumbnail generation."""

from __future__ import annotations

import uuid
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageOps

from config.settings import PAGES_DIR, SUPPORTED_EXTENSIONS, THUMBNAILS_DIR, UPLOADS_DIR, ensure_storage_dirs


def validate_uploaded_file(filename: str, size_bytes: int, max_upload_mb: int) -> tuple[bool, str]:
    """Validate extension and size constraints for an uploaded document."""
    if not filename or "." not in filename:
        return False, "Invalid filename: missing file extension."
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(e.upper() for e in SUPPORTED_EXTENSIONS))
        return False, f"Unsupported format '.{ext}'. Supported formats: {allowed}."
    max_bytes = max_upload_mb * 1024 * 1024
    if size_bytes <= 0:
        return False, "Uploaded file is empty."
    if size_bytes > max_bytes:
        return False, f"File exceeds maximum allowed size of {max_upload_mb} MB."
    return True, ""


def save_uploaded_bytes(filename: str, file_bytes: bytes, uploads_dir: Path | None = None) -> Path:
    """Persist uploaded bytes safely with a collision-free prefix."""
    ensure_storage_dirs()
    target_dir = uploads_dir or UPLOADS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name.replace(" ", "_")
    unique_name = f"{uuid.uuid4().hex[:10]}_{safe_name}"
    dest = target_dir / unique_name
    dest.write_bytes(file_bytes)
    return dest


def create_thumbnail(image: Image.Image, doc_uid: str, thumbs_dir: Path | None = None) -> Path:
    """Generate a crisp 120x120 thumbnail for table rows."""
    ensure_storage_dirs()
    target_dir = thumbs_dir or THUMBNAILS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    thumb = ImageOps.contain(image.convert("RGB"), (140, 140))
    thumb_path = target_dir / f"{doc_uid}_thumb.png"
    thumb.save(thumb_path, format="PNG")
    return thumb_path


def extract_document_pages(
    file_path: Path,
    doc_uid: str,
    pages_dir: Path | None = None,
    dpi: int = 220,
) -> list[Path]:
    """
    Extract rendered PNG page images from an image (JPG/PNG/TIFF) or PDF file.
    Multi-frame TIFFs and multi-page PDFs are split into per-page PNGs.
    """
    ensure_storage_dirs()
    target_dir = (pages_dir or PAGES_DIR) / doc_uid
    target_dir.mkdir(parents=True, exist_ok=True)
    ext = file_path.suffix.lower().lstrip(".")
    saved_pages: list[Path] = []

    if ext == "pdf":
        pdf = pdfium.PdfDocument(str(file_path))
        try:
            scale = dpi / 72.0
            for idx in range(len(pdf)):
                page = pdf[idx]
                bitmap = page.render(scale=scale)
                pil_img = bitmap.to_pil().convert("RGB")
                out_path = target_dir / f"page_{idx + 1:03d}.png"
                pil_img.save(out_path, format="PNG")
                saved_pages.append(out_path)
                page.close()
        finally:
            pdf.close()
    else:
        with Image.open(file_path) as img:
            frame_count = getattr(img, "n_frames", 1)
            for idx in range(frame_count):
                img.seek(idx)
                rgb = ImageOps.exif_transpose(img).convert("RGB")
                out_path = target_dir / f"page_{idx + 1:03d}.png"
                rgb.save(out_path, format="PNG")
                saved_pages.append(out_path)

    if not saved_pages:
        raise ValueError("No pages could be extracted from the uploaded document.")

    return saved_pages

"""OpenCV image preprocessing pipeline for handwritten and printed documents."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np
from PIL import Image


def pil_to_bgr(image: Image.Image) -> np.ndarray:
    """Convert a PIL Image to an OpenCV BGR ndarray."""
    rgb = image.convert("RGB")
    return cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)


def bgr_to_pil(image_bgr: np.ndarray) -> Image.Image:
    """Convert an OpenCV BGR or grayscale ndarray back to a PIL Image."""
    if len(image_bgr.shape) == 2:
        return Image.fromarray(image_bgr, mode="L").convert("RGB")
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)


def rotate_image(image: Image.Image, angle_degrees: int) -> Image.Image:
    """Rotate a PIL image by multiples of 90 degrees cleanly without cropping."""
    normalized = angle_degrees % 360
    if normalized == 0:
        return image
    if normalized == 90:
        return image.rotate(-90, expand=True)
    if normalized == 180:
        return image.rotate(180, expand=True)
    if normalized == 270:
        return image.rotate(-270, expand=True)
    return image.rotate(-normalized, expand=True, fillcolor="white")


def crop_image_percent(
    image: Image.Image,
    left_pct: float = 0.0,
    top_pct: float = 0.0,
    right_pct: float = 100.0,
    bottom_pct: float = 100.0,
) -> Image.Image:
    """Crop a PIL image using percentage coordinates (0-100)."""
    width, height = image.size
    left = max(0, min(width - 10, int(width * (left_pct / 100.0))))
    top = max(0, min(height - 10, int(height * (top_pct / 100.0))))
    right = max(left + 10, min(width, int(width * (right_pct / 100.0))))
    bottom = max(top + 10, min(height, int(height * (bottom_pct / 100.0))))
    return image.crop((left, top, right, bottom))


def estimate_skew_angle(gray: np.ndarray) -> float:
    """Estimate document skew angle in degrees using foreground pixel orientation."""
    inverted = cv2.bitwise_not(gray)
    _, binary = cv2.threshold(inverted, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(binary > 0))
    if len(coords) < 50:
        return 0.0
    rect = cv2.minAreaRect(coords)
    angle = rect[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    # Ignore tiny jitter or large 90-degree false detections on sparse notes
    if abs(angle) < 0.4 or abs(angle) > 20.0:
        return 0.0
    return float(angle)


def deskew_image(gray: np.ndarray) -> tuple[np.ndarray, float]:
    """Deskew a grayscale image if significant skew is detected."""
    angle = estimate_skew_angle(gray)
    if angle == 0.0:
        return gray, 0.0
    height, width = gray.shape[:2]
    center = (width // 2, height // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        gray,
        matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated, angle


def preprocess_image(
    image: Image.Image,
    options: dict[str, Any] | None = None,
) -> tuple[Image.Image, dict[str, Any]]:
    """
    Apply configurable OpenCV preprocessing steps to enhance OCR legibility.

    Returns the processed PIL image and metadata describing applied operations.
    """
    opts = options or {}
    bgr = pil_to_bgr(image)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    applied: list[str] = []
    skew_detected = 0.0

    # Upscale small images so Tesseract LSTM has enough stroke resolution
    h, w = gray.shape[:2]
    if max(h, w) < 1200:
        scale = min(2.0, 1400.0 / max(h, w))
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        applied.append(f"upscale({scale:.2f}x)")

    if opts.get("noise_reduction", True):
        strength = int(opts.get("denoise_strength", 7))
        strength = max(3, min(15, strength))
        gray = cv2.fastNlMeansDenoising(gray, None, h=strength, templateWindowSize=7, searchWindowSize=21)
        applied.append("noise_reduction")

    if opts.get("contrast_enhancement", True):
        clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
        gray = clahe.apply(gray)
        applied.append("contrast_clahe")

    if opts.get("deskew", True):
        gray, skew_detected = deskew_image(gray)
        if skew_detected != 0.0:
            applied.append(f"deskew({skew_detected:.2f}deg)")

    if opts.get("thresholding", True):
        method = str(opts.get("threshold_method", "adaptive")).lower()
        if method == "otsu":
            _, gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            applied.append("otsu_threshold")
        else:
            gray = cv2.adaptiveThreshold(
                gray,
                255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                31,
                11,
            )
            applied.append("adaptive_threshold")

    return bgr_to_pil(gray), {
        "applied_steps": applied,
        "skew_angle_deg": round(skew_detected, 2),
        "processed_size": (gray.shape[1], gray.shape[0]),
    }


def preprocess_for_handwriting_trocr(
    image: Image.Image,
    options: dict[str, Any] | None = None,
) -> Image.Image:
    """
    Prepare a natural RGB/grayscale image for TrOCR handwriting recognition.

    Applies optional denoising, CLAHE luminance contrast enhancement, and deskewing
    while preserving anti-aliased pen strokes (avoiding harsh binary thresholding).
    """
    opts = options or {}
    bgr = pil_to_bgr(image)

    if opts.get("noise_reduction", True):
        bgr = cv2.bilateralFilter(bgr, d=5, sigmaColor=35, sigmaSpace=35)

    if opts.get("contrast_enhancement", True):
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
        l_chan, a_chan, b_chan = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
        l_chan = clahe.apply(l_chan)
        bgr = cv2.cvtColor(cv2.merge((l_chan, a_chan, b_chan)), cv2.COLOR_LAB2BGR)

    if opts.get("deskew", True):
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        angle = estimate_skew_angle(gray)
        if angle != 0.0:
            h, w = bgr.shape[:2]
            matrix = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
            bgr = cv2.warpAffine(
                bgr,
                matrix,
                (w, h),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE,
            )

    return bgr_to_pil(bgr)

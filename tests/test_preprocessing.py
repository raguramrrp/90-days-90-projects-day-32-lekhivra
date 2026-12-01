"""Unit tests for OpenCV preprocessing, rotation, and cropping."""

from __future__ import annotations

from PIL import Image, ImageDraw

from ocr.preprocessing import crop_image_percent, preprocess_image, rotate_image


def _make_sample_image(width: int = 800, height: int = 400) -> Image.Image:
    img = Image.new("RGB", (width, height), (250, 249, 245))
    draw = ImageDraw.Draw(img)
    draw.text((60, 120), "LEKHIVRA Handwritten Test Line", fill=(20, 35, 70))
    return img


def test_rotate_image_90_swaps_dimensions() -> None:
    img = _make_sample_image(800, 400)
    rotated = rotate_image(img, 90)
    assert rotated.size == (400, 800)


def test_crop_image_percent_bounds() -> None:
    img = _make_sample_image(1000, 500)
    cropped = crop_image_percent(img, 10, 20, 90, 80)
    assert cropped.size == (800, 300)


def test_preprocess_image_applies_configured_steps() -> None:
    img = _make_sample_image(600, 300)
    processed, meta = preprocess_image(
        img,
        {
            "noise_reduction": True,
            "deskew": True,
            "contrast_enhancement": True,
            "thresholding": True,
            "threshold_method": "adaptive",
            "denoise_strength": 5,
        },
    )
    assert processed.mode == "RGB"
    assert "noise_reduction" in meta["applied_steps"]
    assert "contrast_clahe" in meta["applied_steps"]
    assert "adaptive_threshold" in meta["applied_steps"]
    assert meta["processed_size"][0] >= 600

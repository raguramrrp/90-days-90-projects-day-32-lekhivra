"""OpenCV illumination-normalized handwritten line segmentation for scans and phone photos."""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image


def normalize_page_illumination(image: Image.Image) -> np.ndarray:
    """
    Normalize uneven camera lighting and shadows on paper photos while keeping ink dark.
    Returns a clean uint8 grayscale ndarray.
    """
    rgb = np.array(image.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    h, w = gray.shape[:2]

    # Kernel size proportional to image dimensions so broad shadows flatten out, not ink strokes
    ksize = max(31, int(min(h, w) * 0.08) | 1)
    ksize = min(ksize, 101)
    bg = cv2.GaussianBlur(gray, (ksize, ksize), 0)
    norm = cv2.divide(gray, np.maximum(bg, 1), scale=252)
    return np.clip(norm, 0, 255).astype(np.uint8)


def _suppress_grid_and_margin_lines(ink_mask: np.ndarray, width: int, height: int) -> np.ndarray:
    """Remove horizontal ruled lines, vertical margin lines, and outer border desk artifacts."""
    cleaned = ink_mask.copy()

    bx = max(8, int(width * 0.025))
    by = max(8, int(height * 0.025))
    cleaned[:by, :] = 0
    cleaned[-by:, :] = 0
    cleaned[:, :bx] = 0
    cleaned[:, -bx:] = 0

    horiz_kernel_w = max(45, int(width * 0.35))
    horiz_lines = cv2.morphologyEx(
        cleaned,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (horiz_kernel_w, 1)),
    )
    vert_kernel_h = max(45, int(height * 0.25))
    vert_lines = cv2.morphologyEx(
        cleaned,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (1, vert_kernel_h)),
    )
    axis_union = cv2.dilate(
        cv2.bitwise_or(horiz_lines, vert_lines),
        cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)),
        iterations=1,
    )
    cleaned = cv2.subtract(cleaned, axis_union)

    min_len = max(120, int(min(width, height) * 0.28))
    lines = cv2.HoughLinesP(
        cleaned,
        rho=1,
        theta=np.pi / 360.0,
        threshold=100,
        minLineLength=min_len,
        maxLineGap=12,
    )
    if lines is not None:
        for seg in np.reshape(lines, (-1, 4)):
            x1, y1, x2, y2 = int(seg[0]), int(seg[1]), int(seg[2]), int(seg[3])
            dx = abs(x2 - x1)
            dy = abs(y2 - y1)
            if dy <= max(18, int(0.08 * dx)) or dx <= max(18, int(0.08 * dy)):
                cv2.line(cleaned, (x1, y1), (x2, y2), 0, thickness=5)

    return cleaned


def segment_handwritten_lines(
    image: Image.Image,
    min_line_height: int | None = None,
    min_line_width: int | None = None,
) -> list[Image.Image]:
    """
    Detect and crop individual handwritten text lines top-to-bottom from a page image.

    Handles both clean 300-DPI scans and unevenly lit phone-camera photos by
    normalizing background illumination before extracting tight line crops.
    """
    norm_gray = normalize_page_illumination(image)
    h, w = norm_gray.shape[:2]

    min_h = min_line_height if min_line_height is not None else max(12, int(h * 0.012))
    min_w = min_line_width if min_line_width is not None else max(28, int(w * 0.03))

    # Threshold on normalized paper: pen strokes are noticeably darker than normalized white (252)
    blurred = cv2.GaussianBlur(norm_gray, (3, 3), 0)
    _, otsu_inv = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    adapt_inv = cv2.adaptiveThreshold(
        blurred,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        35,
        18,
    )
    # Combining Otsu + adaptive keeps genuine dark ink while dropping faint paper grain
    ink_mask = cv2.bitwise_and(otsu_inv, adapt_inv)

    ink_clean = _suppress_grid_and_margin_lines(ink_mask, w, h)
    ink_clean = cv2.morphologyEx(
        ink_clean,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2)),
    )

    if cv2.countNonZero(ink_clean) < 40:
        return []

    dilate_w = max(20, min(42, int(w * 0.03)))
    dilated = cv2.dilate(
        ink_clean,
        cv2.getStructuringElement(cv2.MORPH_RECT, (dilate_w, 2)),
        iterations=1,
    )

    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes: list[tuple[int, int, int, int]] = []
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw < min_w or bh < min_h:
            continue
        if bw > w * 0.94 and bh > h * 0.85:
            continue
        if bw > w * 0.5 and bh < 14:
            continue
        # Reject sparse/empty shadow regions with almost no actual ink pixels
        roi_ink = cv2.countNonZero(ink_clean[y : y + bh, x : x + bw])
        if roi_ink < max(30, int(0.015 * bw * bh)):
            continue
        boxes.append((x, y, x + bw, y + bh))

    if not boxes:
        return []

    # Sort top-to-bottom and merge word boxes lying on the same horizontal text line
    boxes.sort(key=lambda b: (b[1], b[0]))
    merged: list[list[int]] = []
    for x1, y1, x2, y2 in boxes:
        cy = 0.5 * (y1 + y2)
        bh = y2 - y1
        placed = False
        for m in merged:
            m_cy = 0.5 * (m[1] + m[3])
            m_bh = m[3] - m[1]
            overlap = min(y2, m[3]) - max(y1, m[1])
            if overlap >= 0.35 * min(bh, m_bh) and abs(cy - m_cy) <= 0.55 * max(bh, m_bh):
                m[0] = min(m[0], x1)
                m[1] = min(m[1], y1)
                m[2] = max(m[2], x2)
                m[3] = max(m[3], y2)
                placed = True
                break
        if not placed:
            merged.append([x1, y1, x2, y2])

    # Sort top-to-bottom by vertical center (prevents tall ascenders swapping lines)
    merged.sort(key=lambda b: (0.5 * (b[1] + b[3]), b[0]))

    norm_rgb = cv2.cvtColor(norm_gray, cv2.COLOR_GRAY2RGB)
    line_images: list[Image.Image] = []
    pad_x = 10
    pad_y = 6
    for x1, y1, x2, y2 in merged:
        cx1 = max(0, x1 - pad_x)
        cy1 = max(0, y1 - pad_y)
        cx2 = min(w, x2 + pad_x)
        cy2 = min(h, y2 + pad_y)
        if cx2 - cx1 >= min_w and cy2 - cy1 >= min_h:
            crop = norm_rgb[cy1:cy2, cx1:cx2]
            line_images.append(Image.fromarray(crop))

    return line_images


def detect_sideways_orientation(image: Image.Image) -> bool:
    """
    Detect whether a document photo/scan has sideways (90-degree rotated) text lines
    by comparing horizontal stroke coherence at 0 vs 90 degrees.
    """
    def _aspect_score(pil_img: Image.Image) -> tuple[float, int]:
        norm = normalize_page_illumination(pil_img)
        ih, iw = norm.shape[:2]
        blurred = cv2.GaussianBlur(norm, (3, 3), 0)
        _, otsu_inv = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        adapt_inv = cv2.adaptiveThreshold(
            blurred,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            35,
            18,
        )
        ink = cv2.bitwise_and(otsu_inv, adapt_inv)
        ink = _suppress_grid_and_margin_lines(ink, iw, ih)
        ink = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2)))
        dil_w = max(20, min(42, int(iw * 0.03)))
        dil = cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_RECT, (dil_w, 2)), iterations=1)
        contours, _ = cv2.findContours(dil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        ratios: list[float] = []
        for cnt in contours:
            _, _, bw, bh = cv2.boundingRect(cnt)
            if bw * bh < 150:
                continue
            ratios.append(bw / max(1, bh))
        if not ratios:
            return 1.0, 0
        return float(np.median(ratios)), len(ratios)

    aspect_0, count_0 = _aspect_score(image)
    aspect_90, count_90 = _aspect_score(image.rotate(-90, expand=True))
    return (
        count_90 >= 1
        and count_0 >= 1
        and aspect_90 >= 2.2
        and aspect_90 > aspect_0 * 1.45
    )

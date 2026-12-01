"""OpenCV handwritten line segmentation for multi-line documents."""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image


def _suppress_grid_and_margin_lines(ink_mask: np.ndarray, width: int, height: int) -> np.ndarray:
    """
    Remove horizontal ruled lines and vertical margin lines (including slightly skewed ones)
    using morphological line kernels plus Probabilistic Hough Line detection.
    """
    cleaned = ink_mask.copy()

    # 1. Zero out outer 10px border margin to avoid rotated scan edge artifacts
    border = 10
    cleaned[:border, :] = 0
    cleaned[-border:, :] = 0
    cleaned[:, :border] = 0
    cleaned[:, -border:] = 0

    # 2. Axis-aligned morphological line removal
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

    # 3. Angle-tolerant straight ruling/margin suppression via HoughLinesP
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
            # Erase nearly-horizontal ruled lines or nearly-vertical margin lines
            if dy <= max(18, int(0.08 * dx)) or dx <= max(18, int(0.08 * dy)):
                cv2.line(cleaned, (x1, y1), (x2, y2), 0, thickness=5)

    return cleaned


def segment_handwritten_lines(
    image: Image.Image,
    min_line_height: int = 12,
    min_line_width: int = 24,
) -> list[Image.Image]:
    """
    Detect and crop individual handwritten text lines top-to-bottom from a page image.

    Uses an adaptive binary mask internally (suppressing horizontal ruled lines and
    vertical margin lines) to find line bounding boxes, then crops clean RGB regions
    for TrOCR inference.
    """
    rgb = np.array(image.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    h, w = gray.shape[:2]

    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    ink_mask = cv2.adaptiveThreshold(
        blurred,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        35,
        14,
    )

    ink_clean = _suppress_grid_and_margin_lines(ink_mask, w, h)
    ink_clean = cv2.morphologyEx(
        ink_clean,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2)),
    )

    if cv2.countNonZero(ink_clean) < 40:
        return []

    # Join characters & words horizontally without bleeding vertically across lines
    dilate_w = max(18, min(32, int(w * 0.024)))
    dilated = cv2.dilate(
        ink_clean,
        cv2.getStructuringElement(cv2.MORPH_RECT, (dilate_w, 1)),
        iterations=1,
    )

    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes: list[tuple[int, int, int, int]] = []
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw < min_line_width or bh < min_line_height:
            continue
        if bw > w * 0.94 and bh > h * 0.85:
            continue
        # Ignore thin edge-border artifacts
        if bw > w * 0.5 and bh < 14:
            continue
        boxes.append((x, y, x + bw, y + bh))

    if not boxes:
        ys, xs = np.where(ink_clean > 0)
        if len(xs) > 0 and len(ys) > 0:
            boxes = [(int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))]
        else:
            return []

    # Sort top-to-bottom and merge boxes lying on the same horizontal text band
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
            if overlap >= 0.4 * min(bh, m_bh) and abs(cy - m_cy) <= 0.5 * max(bh, m_bh):
                m[0] = min(m[0], x1)
                m[1] = min(m[1], y1)
                m[2] = max(m[2], x2)
                m[3] = max(m[3], y2)
                placed = True
                break
        if not placed:
            merged.append([x1, y1, x2, y2])

    merged.sort(key=lambda b: b[1])

    line_images: list[Image.Image] = []
    pad_x = 8
    pad_y = 4
    for x1, y1, x2, y2 in merged:
        cx1 = max(0, x1 - pad_x)
        cy1 = max(0, y1 - pad_y)
        cx2 = min(w, x2 + pad_x)
        cy2 = min(h, y2 + pad_y)
        if cx2 - cx1 >= min_line_width and cy2 - cy1 >= min_line_height:
            crop = rgb[cy1:cy2, cx1:cx2]
            line_images.append(Image.fromarray(crop))

    return line_images

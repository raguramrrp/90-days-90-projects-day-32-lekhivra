"""Local Hugging Face TrOCR Handwriting Text Recognition engine."""

from __future__ import annotations

import importlib.util
import os
import time
from dataclasses import dataclass
from typing import Optional

from PIL import Image

from config.settings import TROCR_MODEL_ID
from ocr.line_segmenter import detect_sideways_orientation, segment_handwritten_lines

_MODEL_CACHE: dict[str, tuple[object, object, str]] = {}


@dataclass
class TrOCRResult:
    """Result from running TrOCR handwriting inference across segmented page lines."""

    text: str
    duration_sec: float
    line_count: int
    model_id: str
    applied_rotation_deg: int = 0
    warning: Optional[str] = None


def is_trocr_available() -> bool:
    """Return True if torch and transformers are installed without eagerly importing them."""
    return (
        importlib.util.find_spec("torch") is not None
        and importlib.util.find_spec("transformers") is not None
    )


def is_trocr_cached_locally(model_id: str = TROCR_MODEL_ID) -> bool:
    """Check whether the TrOCR config and weights are already present in the local Hugging Face cache."""
    if model_id in _MODEL_CACHE:
        return True
    try:
        from huggingface_hub import try_to_load_from_cache

        cfg = try_to_load_from_cache(repo_id=model_id, filename="config.json")
        has_cfg = isinstance(cfg, str) and os.path.exists(cfg)
        if not has_cfg:
            return False
        for weight_name in ("model.safetensors", "pytorch_model.bin"):
            w_path = try_to_load_from_cache(repo_id=model_id, filename=weight_name)
            if isinstance(w_path, str) and os.path.exists(w_path):
                return True
        return False
    except Exception:
        return False


def load_trocr_model(model_id: str = TROCR_MODEL_ID):
    """Lazily load and cache TrOCRProcessor and VisionEncoderDecoderModel."""
    if model_id in _MODEL_CACHE:
        return _MODEL_CACHE[model_id]

    import torch
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel

    use_local_only = is_trocr_cached_locally(model_id)
    try:
        processor = TrOCRProcessor.from_pretrained(model_id, local_files_only=use_local_only)
        model = VisionEncoderDecoderModel.from_pretrained(model_id, local_files_only=use_local_only)
    except Exception:
        processor = TrOCRProcessor.from_pretrained(model_id)
        model = VisionEncoderDecoderModel.from_pretrained(model_id)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    model.eval()
    _MODEL_CACHE[model_id] = (processor, model, device)
    return processor, model, device


def _alpha_readability_score(text: str) -> float:
    compact = [ch for ch in text if not ch.isspace()]
    if not compact:
        return 0.0
    alphas = sum(1 for ch in compact if ch.isalpha())
    return alphas / len(compact)


def _decode_lines(lines: list[Image.Image], processor, model, device: str, batch_size: int, progress_callback=None) -> str:
    import torch

    decoded_lines: list[str] = []
    total_lines = len(lines)
    with torch.inference_mode():
        for i in range(0, total_lines, batch_size):
            batch_imgs = [img.convert("RGB") for img in lines[i : i + batch_size]]
            pixel_values = processor(images=batch_imgs, return_tensors="pt").pixel_values.to(device)
            generated_ids = model.generate(
                pixel_values,
                max_new_tokens=40,
                num_beams=1,
                no_repeat_ngram_size=3,
                do_sample=False,
            )
            texts = processor.batch_decode(generated_ids, skip_special_tokens=True)
            for t in texts:
                clean = t.strip()
                if clean:
                    decoded_lines.append(clean)
            if progress_callback:
                progress_callback(min(i + len(batch_imgs), total_lines), total_lines)
    return "\n".join(decoded_lines).strip()


def recognize_handwriting_trocr(
    image: Image.Image,
    model_id: str = TROCR_MODEL_ID,
    batch_size: int = 8,
    auto_orient: bool = True,
    progress_callback=None,
) -> TrOCRResult:
    """
    Segment a handwritten page into lines and decode each line using TrOCR.
    Automatically detects 90-degree sideways phone photos when auto_orient is enabled.
    """
    if not is_trocr_available():
        raise RuntimeError(
            "PyTorch and Transformers are required for TrOCR handwriting recognition."
        )

    started = time.perf_counter()
    applied_rot = 0
    working_img = image

    if auto_orient and detect_sideways_orientation(image):
        cand_90 = image.rotate(-90, expand=True)
        lines_90 = segment_handwritten_lines(cand_90)
        if lines_90:
            processor, model, device = load_trocr_model(model_id=model_id)
            text_90 = _decode_lines(lines_90, processor, model, device, batch_size, progress_callback)
            if _alpha_readability_score(text_90) >= 0.55:
                elapsed = round(time.perf_counter() - started, 3)
                return TrOCRResult(
                    text=text_90,
                    duration_sec=elapsed,
                    line_count=len(lines_90),
                    model_id=model_id,
                    applied_rotation_deg=90,
                    warning=None if text_90 else "TrOCR did not decode any legible handwriting on this page.",
                )
            # Check opposite 270-degree orientation if 90 CW looked unreadable
            cand_270 = image.rotate(-270, expand=True)
            lines_270 = segment_handwritten_lines(cand_270)
            if lines_270:
                text_270 = _decode_lines(lines_270, processor, model, device, batch_size)
                if _alpha_readability_score(text_270) > _alpha_readability_score(text_90):
                    elapsed = round(time.perf_counter() - started, 3)
                    return TrOCRResult(
                        text=text_270,
                        duration_sec=elapsed,
                        line_count=len(lines_270),
                        model_id=model_id,
                        applied_rotation_deg=270,
                        warning=None if text_270 else "TrOCR did not decode any legible handwriting on this page.",
                    )
            elapsed = round(time.perf_counter() - started, 3)
            return TrOCRResult(
                text=text_90,
                duration_sec=elapsed,
                line_count=len(lines_90),
                model_id=model_id,
                applied_rotation_deg=90,
                warning=None if text_90 else "TrOCR did not decode any legible handwriting on this page.",
            )

    lines = segment_handwritten_lines(working_img)
    if not lines:
        elapsed = round(time.perf_counter() - started, 3)
        return TrOCRResult(
            text="",
            duration_sec=elapsed,
            line_count=0,
            model_id=model_id,
            applied_rotation_deg=applied_rot,
            warning="No handwritten ink lines were detected on this page.",
        )

    processor, model, device = load_trocr_model(model_id=model_id)
    full_text = _decode_lines(lines, processor, model, device, batch_size, progress_callback)

    elapsed = round(time.perf_counter() - started, 3)
    warning = None
    if not full_text:
        warning = "TrOCR did not decode any legible handwriting on this page."

    return TrOCRResult(
        text=full_text,
        duration_sec=elapsed,
        line_count=len(lines),
        model_id=model_id,
        applied_rotation_deg=applied_rot,
        warning=warning,
    )

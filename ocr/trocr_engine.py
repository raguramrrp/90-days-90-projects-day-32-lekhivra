"""Local Hugging Face TrOCR Handwriting Text Recognition engine."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Optional

from PIL import Image

from config.settings import TROCR_MODEL_ID
from ocr.line_segmenter import segment_handwritten_lines

_MODEL_CACHE: dict[str, tuple[object, object, str]] = {}


@dataclass
class TrOCRResult:
    """Result from running TrOCR handwriting inference across segmented page lines."""

    text: str
    duration_sec: float
    line_count: int
    model_id: str
    warning: Optional[str] = None


def is_trocr_available() -> bool:
    """Return True if torch and transformers are importable in the environment."""
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
        return True
    except ImportError:
        return False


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


def recognize_handwriting_trocr(
    image: Image.Image,
    model_id: str = TROCR_MODEL_ID,
    batch_size: int = 8,
    progress_callback=None,
) -> TrOCRResult:
    """
    Segment a handwritten page into lines and decode each line using TrOCR.
    Uses greedy decoding (num_beams=1) and torch.inference_mode() for ~4x faster CPU throughput.
    """
    if not is_trocr_available():
        raise RuntimeError(
            "PyTorch and Transformers are required for TrOCR handwriting recognition."
        )

    import torch

    started = time.perf_counter()
    lines = segment_handwritten_lines(image)
    if not lines:
        elapsed = round(time.perf_counter() - started, 3)
        return TrOCRResult(
            text="",
            duration_sec=elapsed,
            line_count=0,
            model_id=model_id,
            warning="No handwritten ink lines were detected on this page.",
        )

    processor, model, device = load_trocr_model(model_id=model_id)
    decoded_lines: list[str] = []
    total_lines = len(lines)

    with torch.inference_mode():
        for i in range(0, total_lines, batch_size):
            batch_imgs = [img.convert("RGB") for img in lines[i : i + batch_size]]
            pixel_values = processor(images=batch_imgs, return_tensors="pt").pixel_values.to(device)
            generated_ids = model.generate(
                pixel_values,
                max_new_tokens=64,
                num_beams=1,
                do_sample=False,
            )
            texts = processor.batch_decode(generated_ids, skip_special_tokens=True)
            for t in texts:
                clean = t.strip()
                if clean:
                    decoded_lines.append(clean)
            if progress_callback:
                progress_callback(min(i + len(batch_imgs), total_lines), total_lines)

    elapsed = round(time.perf_counter() - started, 3)
    full_text = "\n".join(decoded_lines).strip()
    warning = None
    if not full_text:
        warning = "TrOCR did not decode any legible handwriting on this page."

    return TrOCRResult(
        text=full_text,
        duration_sec=elapsed,
        line_count=len(lines),
        model_id=model_id,
        warning=warning,
    )

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from app.models.schemas import BoundingBox, OCRWord, PageOCRResult

if TYPE_CHECKING:
    from paddleocr import PaddleOCR
    from PIL.Image import Image

logger = logging.getLogger(__name__)

# Initialised once — PaddleOCR downloads model weights on first run and caches
# them; re-creating the object per request would be very slow.
_ocr: "PaddleOCR | None" = None


def _detect_device() -> str:
    """Return 'gpu' if a CUDA-capable GPU is available, otherwise 'cpu'."""
    try:
        import paddle
        if paddle.device.is_compiled_with_cuda() and paddle.device.cuda.device_count() > 0:
            logger.info("CUDA GPU detected — using GPU for OCR.")
            return "gpu"
    except Exception:
        pass
    logger.info("No CUDA GPU detected — using CPU for OCR.")
    return "cpu"


def get_ocr_engine() -> "PaddleOCR":
    global _ocr
    if _ocr is None:
        try:
            from paddleocr import PaddleOCR
        except ImportError as exc:
            raise RuntimeError(
                "paddleocr is not installed. Run: pip install paddleocr"
            ) from exc
        # Detect available device — GPU if paddle was built with CUDA and a
        # CUDA device is present, otherwise fall back to CPU.
        device = _detect_device()
        logger.info("Initialising PaddleOCR engine on %s (may download models on first run)…", device)

        # Build init kwargs dynamically — PaddleOCR 3.x removed several params
        # (use_gpu, show_log, use_angle_cls) and introduced 'device' instead.
        import inspect
        init_sig = inspect.signature(PaddleOCR.__init__).parameters
        kwargs: dict = {"lang": "en"}
        if "use_angle_cls" in init_sig:
            kwargs["use_angle_cls"] = True
        if "device" in init_sig:
            kwargs["device"] = device
        elif "use_gpu" in init_sig:
            kwargs["use_gpu"] = device == "gpu"
        if "show_log" in init_sig:
            kwargs["show_log"] = False

        _ocr = PaddleOCR(**kwargs)
        logger.info("PaddleOCR engine ready.")
    return _ocr


def _box_to_schema(box: list[list[float]]) -> BoundingBox:
    """Convert PaddleOCR's [[x,y], …] quad to a flat BoundingBox."""
    return BoundingBox(
        x1=box[0][0], y1=box[0][1],
        x2=box[1][0], y2=box[1][1],
        x3=box[2][0], y3=box[2][1],
        x4=box[3][0], y4=box[3][1],
    )


def _parse_ocr_results(raw_results) -> tuple[list[OCRWord], list[str]]:
    """
    Parse PaddleOCR output into words + lines.

    PaddleOCR 2.x returns: [ [ [box, (text, conf)], ... ] ]
    PaddleOCR 3.x returns: [ {"rec_texts": [...], "rec_scores": [...], "rec_polys": [...]} ]
    """
    words: list[OCRWord] = []
    lines: list[str] = []

    if not raw_results:
        return words, lines

    # 3.x format: list of result dicts with plural keys (rec_texts, rec_scores, rec_polys)
    if isinstance(raw_results, list) and raw_results and isinstance(raw_results[0], dict):
        first = raw_results[0]
        if "rec_texts" in first:
            for item in raw_results:
                texts = item.get("rec_texts", [])
                scores = item.get("rec_scores", [])
                polys = item.get("rec_polys", item.get("dt_polys", []))
                for text, score, poly in zip(texts, scores, polys):
                    box = poly.tolist() if hasattr(poly, "tolist") else list(poly)
                    words.append(OCRWord(
                        text=text,
                        confidence=round(float(score), 4),
                        bounding_box=_box_to_schema(box),
                    ))
                    lines.append(text)
        else:
            # Older dict-per-line format (rec_text singular)
            for item in raw_results:
                text = item.get("rec_text", "")
                confidence = float(item.get("rec_score", 0.0))
                box = item.get("dt_boxes", [[0, 0]] * 4)
                words.append(OCRWord(
                    text=text,
                    confidence=round(confidence, 4),
                    bounding_box=_box_to_schema(box),
                ))
                lines.append(text)
        return words, lines

    # 2.x format: nested list — raw_results[0] is the page
    page = raw_results[0] if raw_results else []
    if not page:
        return words, lines
    for line in page:
        box, (text, confidence) = line
        words.append(OCRWord(
            text=text,
            confidence=round(float(confidence), 4),
            bounding_box=_box_to_schema(box),
        ))
        lines.append(text)

    return words, lines


def run_ocr_on_image(image: "Image", page_number: int = 1) -> PageOCRResult:
    """Run PaddleOCR on a PIL Image and return a structured PageOCRResult."""
    import inspect
    import numpy as np

    engine = get_ocr_engine()
    img_array = np.array(image.convert("RGB"))

    # PaddleOCR 3.x dropped the cls kwarg from .ocr()
    ocr_sig = inspect.signature(engine.ocr).parameters
    ocr_kwargs = {"cls": True} if "cls" in ocr_sig else {}
    raw_results = engine.ocr(img_array, **ocr_kwargs)

    words, lines = _parse_ocr_results(raw_results)
    raw_text = "\n".join(lines)
    return PageOCRResult(page_number=page_number, words=words, raw_text=raw_text)


def run_ocr_on_file(path: Path) -> list[PageOCRResult]:
    """
    Run OCR on a single image file.  PDFs must be pre-converted to images
    via pdf_converter.py before calling this function.
    """
    from PIL import Image

    image = Image.open(path)
    return [run_ocr_on_image(image, page_number=1)]

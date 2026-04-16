from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from PIL import Image

logger = logging.getLogger(__name__)

# DPI for rasterising PDF pages.  300 DPI gives good OCR accuracy without
# generating enormous images; increase to 400 for very dense small-print docs.
PDF_DPI = 300


def pdf_to_images(pdf_path: Path) -> list[Image.Image]:
    """
    Convert every page of a PDF to a PIL Image using pdf2image / poppler.

    Raises RuntimeError if poppler is not installed.
    """
    try:
        from pdf2image import convert_from_path
    except ImportError as exc:
        raise RuntimeError(
            "pdf2image is not installed. Run: pip install pdf2image"
        ) from exc

    logger.info("Converting PDF '%s' at %d DPI…", pdf_path.name, PDF_DPI)
    images = convert_from_path(str(pdf_path), dpi=PDF_DPI)
    logger.info("PDF converted — %d page(s).", len(images))
    return images


def save_images_to_temp(images: list[Image.Image]) -> list[Path]:
    """Persist PIL images to a temporary directory and return their paths."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="docpaddle_"))
    paths: list[Path] = []
    for i, img in enumerate(images, start=1):
        dest = tmp_dir / f"page_{i:04d}.png"
        img.save(dest, format="PNG")
        paths.append(dest)
    return paths

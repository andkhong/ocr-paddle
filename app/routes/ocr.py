from __future__ import annotations

import logging
import tempfile
import time
from pathlib import Path

import aiofiles
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.models.schemas import OCRResponse
from app.services.financial_parser import extract_financial_entities
from app.services.ocr_engine import run_ocr_on_image

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ocr", tags=["ocr"])

ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/tiff",
    "image/bmp",
    "image/webp",
    "application/pdf",
}
MAX_FILE_SIZE_MB = 50


def _validate_upload(file: UploadFile) -> None:
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{file.content_type}'. "
            f"Accepted: {', '.join(sorted(ALLOWED_MIME_TYPES))}",
        )


async def _save_upload(file: UploadFile, dest: Path) -> int:
    """Stream upload to disk and return byte count."""
    total = 0
    max_bytes = MAX_FILE_SIZE_MB * 1024 * 1024
    async with aiofiles.open(dest, "wb") as out:
        while chunk := await file.read(1024 * 256):  # 256 KB chunks
            total += len(chunk)
            if total > max_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"File exceeds {MAX_FILE_SIZE_MB} MB limit.",
                )
            await out.write(chunk)
    return total


@router.post("/extract", response_model=OCRResponse, summary="Extract financial data from a document")
async def extract(file: UploadFile = File(..., description="PDF or image of a financial document")):
    """
    Upload a financial document (PDF, PNG, JPG, TIFF) and receive:
    - Full OCR text per page
    - Detected financial entities (amounts, dates, transactions, …)
    """
    _validate_upload(file)
    t0 = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="docpaddle_") as tmp:
        tmp_path = Path(tmp)
        suffix = Path(file.filename or "upload").suffix.lower() or ".bin"
        saved_path = tmp_path / f"upload{suffix}"
        await _save_upload(file, saved_path)

        from PIL import Image

        if file.content_type == "application/pdf":
            from app.services.pdf_converter import pdf_to_images
            images = pdf_to_images(saved_path)
        else:
            images = [Image.open(saved_path)]

        from app.services.ocr_engine import run_ocr_on_image

        page_results = []
        for i, img in enumerate(images, start=1):
            page_results.append(run_ocr_on_image(img, page_number=i))

    full_text = "\n\n".join(p.raw_text for p in page_results)
    entities = extract_financial_entities(full_text)

    elapsed_ms = (time.perf_counter() - t0) * 1000

    return OCRResponse(
        filename=file.filename or "unknown",
        page_count=len(page_results),
        pages=page_results,
        full_text=full_text,
        entities=entities,
        processing_time_ms=round(elapsed_ms, 2),
    )


@router.post("/extract/batch", summary="Extract from multiple documents in one request")
async def extract_batch(files: list[UploadFile] = File(...)):
    """Process up to 10 documents in a single request."""
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 files per batch request.")

    results = []
    for f in files:
        try:
            result = await extract(f)
            results.append(result)
        except HTTPException as exc:
            results.append({"filename": f.filename, "error": exc.detail})

    return JSONResponse(content={"results": [r.model_dump() if hasattr(r, "model_dump") else r for r in results]})

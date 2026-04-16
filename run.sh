#!/bin/bash
# Workaround for duplicate OpenMP libraries on macOS (common with ML frameworks)
export KMP_DUPLICATE_LIB_OK=TRUE

# Skip PaddleOCR's slow model-source connectivity check on startup
export PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True

# Activate venv if not already active.
# NOTE: if the venv is missing paddleocr/paddlepaddle/pdf2image, run:
#   pip install -r requirements.txt
# inside the venv before starting.
if [ -z "$VIRTUAL_ENV" ]; then
  source .venv/bin/activate
fi

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

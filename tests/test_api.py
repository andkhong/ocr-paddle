"""
Integration tests for the FastAPI routes.
Uses httpx.AsyncClient with the ASGI transport — no live server needed.
"""
from __future__ import annotations

import io
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.anyio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "PaddleOCR" in data["ocr_engine"]


@pytest.mark.anyio
async def test_root(client):
    resp = await client.get("/")
    assert resp.status_code == 200


@pytest.mark.anyio
async def test_unsupported_mime(client):
    resp = await client.post(
        "/api/v1/ocr/extract",
        files={"file": ("test.pdf", io.BytesIO(b"data"), "text/plain")},
    )
    assert resp.status_code == 415


@pytest.mark.anyio
async def test_batch_too_many_files(client):
    files = [
        ("files", (f"f{i}.jpg", io.BytesIO(b"x"), "image/jpeg"))
        for i in range(11)
    ]
    resp = await client.post("/api/v1/ocr/extract/batch", files=files)
    assert resp.status_code == 400

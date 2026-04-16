from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    bank_statement = "bank_statement"
    invoice = "invoice"
    receipt = "receipt"
    tax_document = "tax_document"
    unknown = "unknown"


class BoundingBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float
    x3: float
    y3: float
    x4: float
    y4: float


class OCRWord(BaseModel):
    text: str
    confidence: float
    bounding_box: BoundingBox


class PageOCRResult(BaseModel):
    page_number: int
    words: list[OCRWord]
    raw_text: str


class MonetaryAmount(BaseModel):
    raw: str
    amount: float
    currency: str = "USD"


class Transaction(BaseModel):
    date: str | None = None
    description: str | None = None
    debit: MonetaryAmount | None = None
    credit: MonetaryAmount | None = None
    balance: MonetaryAmount | None = None


class FinancialEntities(BaseModel):
    document_type: DocumentType = DocumentType.unknown
    dates: list[str] = Field(default_factory=list)
    monetary_amounts: list[MonetaryAmount] = Field(default_factory=list)
    account_numbers: list[str] = Field(default_factory=list)
    routing_numbers: list[str] = Field(default_factory=list)
    transactions: list[Transaction] = Field(default_factory=list)
    vendor_name: str | None = None
    total_amount: MonetaryAmount | None = None
    tax_amount: MonetaryAmount | None = None
    subtotal_amount: MonetaryAmount | None = None
    invoice_number: str | None = None
    tax_id: str | None = None
    period_start: str | None = None
    period_end: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class OCRResponse(BaseModel):
    filename: str
    page_count: int
    pages: list[PageOCRResult]
    full_text: str
    entities: FinancialEntities
    processing_time_ms: float


class HealthResponse(BaseModel):
    status: str
    ocr_engine: str
    version: str

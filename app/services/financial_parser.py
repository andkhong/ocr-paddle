"""
financial_parser.py
-------------------
Extracts structured financial entities from raw OCR text.

Handles: bank statements, invoices, receipts, and generic tax documents.
"""
from __future__ import annotations

import re
from typing import Any

from app.models.schemas import (
    DocumentType,
    FinancialEntities,
    MonetaryAmount,
    Transaction,
)

# ---------------------------------------------------------------------------
# Compiled patterns
# ---------------------------------------------------------------------------

# Monetary amounts: $1,234.56 | 1,234.56 | USD 1,234.56 | 1.234,56 (EU style)
_CURRENCY_SYMBOLS = r"(?:USD|EUR|GBP|CAD|AUD|CHF|JPY|CNY|INR|MXN|SGD|HKD|NZD|\$|€|£|¥|₹|₩|₪)"
_AMOUNT_RE = re.compile(
    rf"(?:{_CURRENCY_SYMBOLS}\s*)?"
    r"(\d{1,3}(?:[,\.]\d{3})*(?:[,\.]\d{1,2})?)"
    rf"(?:\s*{_CURRENCY_SYMBOLS})?",
    re.IGNORECASE,
)
_CURRENCY_PREFIX_RE = re.compile(
    rf"({_CURRENCY_SYMBOLS})\s*([\d,\.]+)", re.IGNORECASE
)

# Dates — covers most common formats seen on financial docs
_DATE_RE = re.compile(
    r"\b(?:"
    r"\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4}"          # 01/15/2024
    r"|\d{4}[\/\-\.]\d{1,2}[\/\-\.]\d{1,2}"            # 2024-01-15
    r"|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    r"\.?\s+\d{1,2},?\s+\d{4}"                          # Jan 15, 2024
    r"|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    r"\.?\s+\d{4}"                                       # 15 Jan 2024
    r")\b",
    re.IGNORECASE,
)

# US bank account numbers (8–17 digits, often near "account" keyword)
_ACCOUNT_RE = re.compile(
    r"(?:account\s*(?:no|num|number|#)?[\s:\-]*|acct[\s:\-]*)(\d{8,17})\b",
    re.IGNORECASE,
)
# Also catch masked account numbers: ****1234 / XXXX-1234
_MASKED_ACCOUNT_RE = re.compile(r"(?:\*{3,}|x{3,}|•{3,})(\d{3,6})\b", re.IGNORECASE)

# US routing numbers (exactly 9 digits near "routing" keyword)
_ROUTING_RE = re.compile(
    r"(?:routing\s*(?:no|num|number|#)?[\s:\-]*)(\d{9})\b", re.IGNORECASE
)

# Invoice / reference numbers — require a colon/separator on the same line to
# avoid crossing newlines and matching unrelated words (e.g. "INVOICE\n\nFrom:…")
_INVOICE_RE = re.compile(
    r"(?:invoice|inv|bill|ref(?:erence)?)\s*(?:no|num|number|#)?[^\S\n]*[:.\-#][^\S\n]*([A-Z0-9\-]{3,20})\b",
    re.IGNORECASE,
)

# Tax / EIN / VAT IDs
_TAX_ID_RE = re.compile(
    r"(?:tax\s*id|ein|vat\s*(?:no|number|reg(?:istration)?)?|gst\s*(?:no|number)?)[\s:\-#]*"
    r"([A-Z0-9\-]{5,20})\b",
    re.IGNORECASE,
)

# Vendor / payee name: usually the first non-empty line or near "from:" / "vendor:"
_VENDOR_RE = re.compile(
    r"(?:from|vendor|merchant|payee|biller|company)[\s:\-]+(.+)", re.IGNORECASE
)

# Statement period
_PERIOD_RE = re.compile(
    r"(?:statement\s+period|period|from|for\s+the\s+period)[\s:\-]+(.+?)(?:\s+to\s+|\s*[-–—]\s*)(.+?)(?:\n|$)",
    re.IGNORECASE,
)

# Transaction row: date  description  amount  [balance]
_TX_ROW_RE = re.compile(
    r"(\d{1,2}[\/\-]\d{1,2}(?:[\/\-]\d{2,4})?)"   # date
    r"\s{1,6}"
    r"(.{3,60}?)"                                    # description (non-greedy)
    r"\s{1,6}"
    r"([\-\(]?\$?[\d,]+\.\d{2}\)?)+"               # one or more amounts
    r"(?:\s{1,6}([\-\(]?\$?[\d,]+\.\d{2}\)?))?",   # optional balance
    re.IGNORECASE,
)

# Keywords that hint at document type
_BANK_KWS = re.compile(
    r"\b(?:account\s+statement|bank\s+statement|balance|deposit|withdrawal|"
    r"routing\s+number|available\s+balance|beginning\s+balance|ending\s+balance)\b",
    re.IGNORECASE,
)
_INVOICE_KWS = re.compile(
    r"\b(?:invoice|bill\s+to|ship\s+to|due\s+date|payment\s+terms|purchase\s+order|po\s+#)\b",
    re.IGNORECASE,
)
_RECEIPT_KWS = re.compile(
    r"\b(?:receipt|thank\s+you\s+for|order\s+(?:total|#)|subtotal|cashier|store\s+#)\b",
    re.IGNORECASE,
)
_TAX_KWS = re.compile(
    r"\b(?:form\s+w-?2|form\s+1099|form\s+1040|taxable\s+income|federal\s+tax|"
    r"irs|adjusted\s+gross\s+income)\b",
    re.IGNORECASE,
)

# Totals / subtotals
_TOTAL_RE = re.compile(
    r"(?:^|\n)(?:total|grand\s+total|amount\s+due|balance\s+due|total\s+due)"
    r"[\s:\-]*(\$?[\d,]+\.\d{2})",
    re.IGNORECASE | re.MULTILINE,
)
_SUBTOTAL_RE = re.compile(
    r"(?:^|\n)(?:sub\s*total|subtotal|net\s+amount)"
    r"[\s:\-]*(\$?[\d,]+\.\d{2})",
    re.IGNORECASE | re.MULTILINE,
)
_TAX_AMT_RE = re.compile(
    r"(?:^|\n)(?:tax|vat|gst|sales\s+tax|hst)"
    r"(?:\s*\([^)]+\))?"           # optional note like (8.5%)
    r"[\s:\-]*(\$?[\d,]+\.\d{2})",
    re.IGNORECASE | re.MULTILINE,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_amount(raw: str) -> float:
    """Normalise an amount string to a float, handling commas and EU formats."""
    cleaned = re.sub(r"[^\d,\.\-\(\)]", "", raw)
    negative = cleaned.startswith("(") and cleaned.endswith(")")
    cleaned = cleaned.strip("()")
    # Detect EU format: 1.234,56
    if re.search(r"\.\d{3},\d{2}$", cleaned):
        cleaned = cleaned.replace(".", "").replace(",", ".")
    else:
        cleaned = cleaned.replace(",", "")
    try:
        value = float(cleaned)
        return -value if negative else value
    except ValueError:
        return 0.0


def _detect_currency(raw: str) -> str:
    m = _CURRENCY_PREFIX_RE.search(raw)
    if m:
        sym = m.group(1).upper()
        mapping = {"$": "USD", "€": "EUR", "£": "GBP", "¥": "JPY", "₹": "INR"}
        return mapping.get(sym, sym)
    return "USD"


def _make_monetary(raw: str) -> MonetaryAmount:
    return MonetaryAmount(
        raw=raw.strip(),
        amount=_parse_amount(raw),
        currency=_detect_currency(raw),
    )


# ---------------------------------------------------------------------------
# Document-type classifier
# ---------------------------------------------------------------------------

def _classify(text: str) -> DocumentType:
    scores: dict[DocumentType, int] = {
        DocumentType.bank_statement: len(_BANK_KWS.findall(text)),
        DocumentType.invoice: len(_INVOICE_KWS.findall(text)),
        DocumentType.receipt: len(_RECEIPT_KWS.findall(text)),
        DocumentType.tax_document: len(_TAX_KWS.findall(text)),
    }
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] > 0 else DocumentType.unknown


# ---------------------------------------------------------------------------
# Entity extractors
# ---------------------------------------------------------------------------

def _extract_dates(text: str) -> list[str]:
    return list(dict.fromkeys(_DATE_RE.findall(text)))  # deduplicate, preserve order


def _extract_amounts(text: str) -> list[MonetaryAmount]:
    seen: set[str] = set()
    results: list[MonetaryAmount] = []
    for m in _AMOUNT_RE.finditer(text):
        raw = m.group(0).strip()
        if raw and raw not in seen and _parse_amount(raw) != 0.0:
            seen.add(raw)
            results.append(_make_monetary(raw))
    return results


def _extract_accounts(text: str) -> list[str]:
    found = _ACCOUNT_RE.findall(text) + _MASKED_ACCOUNT_RE.findall(text)
    return list(dict.fromkeys(found))


def _extract_routing(text: str) -> list[str]:
    return list(dict.fromkeys(_ROUTING_RE.findall(text)))


def _extract_transactions(text: str) -> list[Transaction]:
    txns: list[Transaction] = []
    for m in _TX_ROW_RE.finditer(text):
        date_str = m.group(1)
        desc = m.group(2).strip() if m.group(2) else None
        amounts = re.findall(r"[\-\(]?\$?[\d,]+\.\d{2}\)?", m.group(0)[len(date_str) + len(desc or ""):])
        debit = credit = balance = None
        if amounts:
            first = _make_monetary(amounts[0])
            if first.amount < 0:
                debit = first
            else:
                credit = first
        if len(amounts) >= 2:
            balance = _make_monetary(amounts[-1])
        txns.append(Transaction(date=date_str, description=desc, debit=debit, credit=credit, balance=balance))
    return txns


def _extract_first_match(pattern: re.Pattern, text: str, group: int = 1) -> str | None:
    m = pattern.search(text)
    return m.group(group).strip() if m else None


def _extract_vendor(text: str) -> str | None:
    m = _VENDOR_RE.search(text)
    if m:
        return m.group(1).strip()
    # Fall back: first non-empty, non-numeric line (often a company name on receipts)
    for line in text.splitlines():
        line = line.strip()
        if line and not re.match(r"^[\d\W]+$", line) and len(line) > 3:
            return line
    return None


def _extract_period(text: str) -> tuple[str | None, str | None]:
    m = _PERIOD_RE.search(text)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return None, None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_financial_entities(full_text: str) -> FinancialEntities:
    """
    Parse raw OCR text and return a populated FinancialEntities object.
    """
    doc_type = _classify(full_text)
    dates = _extract_dates(full_text)
    amounts = _extract_amounts(full_text)
    accounts = _extract_accounts(full_text)
    routing = _extract_routing(full_text)
    transactions = _extract_transactions(full_text)
    vendor = _extract_vendor(full_text)
    invoice_num = _extract_first_match(_INVOICE_RE, full_text)
    tax_id = _extract_first_match(_TAX_ID_RE, full_text)
    period_start, period_end = _extract_period(full_text)

    total_raw = _extract_first_match(_TOTAL_RE, full_text)
    subtotal_raw = _extract_first_match(_SUBTOTAL_RE, full_text)
    tax_amt_raw = _extract_first_match(_TAX_AMT_RE, full_text)

    meta: dict[str, Any] = {}
    if doc_type == DocumentType.bank_statement and dates:
        meta["statement_dates_found"] = len(dates)
    if transactions:
        meta["transaction_count"] = len(transactions)

    return FinancialEntities(
        document_type=doc_type,
        dates=dates,
        monetary_amounts=amounts,
        account_numbers=accounts,
        routing_numbers=routing,
        transactions=transactions,
        vendor_name=vendor,
        total_amount=_make_monetary(total_raw) if total_raw else None,
        tax_amount=_make_monetary(tax_amt_raw) if tax_amt_raw else None,
        subtotal_amount=_make_monetary(subtotal_raw) if subtotal_raw else None,
        invoice_number=invoice_num,
        tax_id=tax_id,
        period_start=period_start,
        period_end=period_end,
        metadata=meta,
    )

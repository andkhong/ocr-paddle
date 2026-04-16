"""
Unit tests for the financial entity parser.
No OCR engine or GPU required — parses raw text directly.
"""
import pytest
from app.services.financial_parser import extract_financial_entities
from app.models.schemas import DocumentType


BANK_STATEMENT = """
First National Bank
Account Statement

Account Number: 123456789
Routing Number: 021000021
Statement Period: January 1, 2024 to January 31, 2024

Beginning Balance: $5,432.10

Date        Description                   Withdrawals    Deposits    Balance
01/03/2024  Amazon Purchase               $129.99                    $5,302.11
01/07/2024  Direct Deposit - Employer                    $3,500.00   $8,802.11
01/12/2024  Utility Bill Payment          $87.50                     $8,714.61
01/15/2024  ATM Withdrawal                $200.00                    $8,514.61
01/22/2024  Grocery Store                 $156.23                    $8,358.38
01/28/2024  Online Transfer               $500.00                    $7,858.38

Ending Balance: $7,858.38
"""

INVOICE = """
INVOICE

From: Acme Corp
123 Business St, New York, NY 10001
Tax ID: 12-3456789

Invoice #: INV-2024-0042
Date: February 15, 2024
Due Date: March 15, 2024

Bill To:
Customer Name
456 Main St

Description                 Qty    Unit Price    Total
Web Development Services    40     $150.00       $6,000.00
Hosting & Maintenance       1      $299.00       $299.00

Subtotal:    $6,299.00
Tax (8.5%):  $535.42
Total Due:   $6,834.42
"""

RECEIPT = """
WHOLE FOODS MARKET
Store #512 | Cashier: James

Receipt #: 20240310-00441
Date: March 10, 2024

Organic Apples              $4.99
Almond Milk 64oz            $5.49
Sourdough Bread             $6.99
Greek Yogurt                $3.79
Sparkling Water 12pk        $8.99

Subtotal:    $30.25
Tax:          $2.57
Total:       $32.82

Thank you for shopping!
"""


def test_bank_statement_classification():
    result = extract_financial_entities(BANK_STATEMENT)
    assert result.document_type == DocumentType.bank_statement


def test_bank_statement_account_number():
    result = extract_financial_entities(BANK_STATEMENT)
    assert "123456789" in result.account_numbers


def test_bank_statement_routing_number():
    result = extract_financial_entities(BANK_STATEMENT)
    assert "021000021" in result.routing_numbers


def test_bank_statement_dates():
    result = extract_financial_entities(BANK_STATEMENT)
    assert len(result.dates) >= 3


def test_bank_statement_amounts():
    result = extract_financial_entities(BANK_STATEMENT)
    assert len(result.monetary_amounts) > 0
    raw_amounts = [a.raw for a in result.monetary_amounts]
    # Spot-check a known value appears
    assert any("5,432.10" in r or "3,500.00" in r for r in raw_amounts)


def test_invoice_classification():
    result = extract_financial_entities(INVOICE)
    assert result.document_type == DocumentType.invoice


def test_invoice_number():
    result = extract_financial_entities(INVOICE)
    assert result.invoice_number is not None
    assert "2024" in result.invoice_number or "0042" in result.invoice_number


def test_invoice_tax_id():
    result = extract_financial_entities(INVOICE)
    assert result.tax_id is not None


def test_invoice_total():
    result = extract_financial_entities(INVOICE)
    assert result.total_amount is not None
    assert abs(result.total_amount.amount - 6834.42) < 0.01


def test_invoice_subtotal():
    result = extract_financial_entities(INVOICE)
    assert result.subtotal_amount is not None
    assert abs(result.subtotal_amount.amount - 6299.00) < 0.01


def test_invoice_tax_amount():
    result = extract_financial_entities(INVOICE)
    assert result.tax_amount is not None
    assert abs(result.tax_amount.amount - 535.42) < 0.01


def test_receipt_classification():
    result = extract_financial_entities(RECEIPT)
    assert result.document_type == DocumentType.receipt


def test_receipt_total():
    result = extract_financial_entities(RECEIPT)
    assert result.total_amount is not None
    assert abs(result.total_amount.amount - 32.82) < 0.01


def test_empty_text():
    result = extract_financial_entities("")
    assert result.document_type == DocumentType.unknown
    assert result.dates == []
    assert result.monetary_amounts == []

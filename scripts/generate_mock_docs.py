"""
generate_mock_docs.py
---------------------
Generates realistic mock financial documents as PDFs for OCR testing.

Documents produced:
  mock_docs/bank_statement.pdf   - 2-page bank statement
  mock_docs/invoice.pdf          - vendor invoice
  mock_docs/receipt.pdf          - retail receipt
  mock_docs/tax_1099.pdf         - 1099-MISC tax form

Run:
  python scripts/generate_mock_docs.py
"""
from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

OUT_DIR = Path(__file__).parent.parent / "mock_docs"
OUT_DIR.mkdir(exist_ok=True)

# ── Shared helpers ─────────────────────────────────────────────────────────────

def base_pdf(orientation: str = "P") -> FPDF:
    pdf = FPDF(orientation=orientation, unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(20, 20, 20)
    return pdf


def header_block(pdf: FPDF, title: str, subtitle: str = "") -> None:
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, title, ln=True)
    if subtitle:
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 6, subtitle, ln=True)
    pdf.ln(4)
    pdf.set_draw_color(100, 100, 100)
    pdf.set_line_width(0.4)
    pdf.line(20, pdf.get_y(), 190, pdf.get_y())
    pdf.ln(4)


def kv(pdf: FPDF, label: str, value: str, label_w: int = 55) -> None:
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(label_w, 6, label)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 6, value, ln=True)


def section_title(pdf: FPDF, text: str) -> None:
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_fill_color(230, 230, 230)
    pdf.cell(0, 7, f"  {text}", ln=True, fill=True)
    pdf.ln(1)


def table_row(pdf: FPDF, cols: list[tuple[str, int, str]], fill: bool = False) -> None:
    """cols = list of (text, width, align)"""
    if fill:
        pdf.set_fill_color(245, 245, 245)
    for text, w, align in cols:
        pdf.cell(w, 6, text, border=0, align=align, fill=fill)
    pdf.ln()


def table_header(pdf: FPDF, cols: list[tuple[str, int, str]]) -> None:
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_fill_color(50, 80, 120)
    pdf.set_text_color(255, 255, 255)
    for text, w, align in cols:
        pdf.cell(w, 7, text, border=0, align=align, fill=True)
    pdf.ln()
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 8)


# ── 1. Bank Statement ──────────────────────────────────────────────────────────

def generate_bank_statement() -> Path:
    pdf = base_pdf()

    # ── Page 1 ──
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(30, 60, 120)
    pdf.cell(0, 12, "FIRST NATIONAL BANK", ln=True)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, "1 Banking Plaza, New York, NY 10001  |  1-800-555-0100  |  www.fnbank.example", ln=True)
    pdf.ln(3)
    pdf.set_draw_color(30, 60, 120)
    pdf.set_line_width(0.8)
    pdf.line(20, pdf.get_y(), 190, pdf.get_y())
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "ACCOUNT STATEMENT", ln=True)
    pdf.ln(2)

    kv(pdf, "Account Holder:", "Jane A. Doe")
    kv(pdf, "Address:", "456 Elm Street, Apt 3B, Brooklyn, NY 11201")
    kv(pdf, "Account Number:", "****  ****  4892")
    kv(pdf, "Routing Number:", "021000021")
    kv(pdf, "Account Type:", "Premier Checking")
    kv(pdf, "Statement Period:", "March 1, 2025  to  March 31, 2025")
    kv(pdf, "Statement Date:", "April 1, 2025")
    pdf.ln(4)

    section_title(pdf, "ACCOUNT SUMMARY")
    pdf.set_font("Helvetica", "", 9)
    kv(pdf, "Beginning Balance (Mar 1):", "$12,450.88")
    kv(pdf, "Total Deposits / Credits:", "+ $8,720.00")
    kv(pdf, "Total Withdrawals / Debits:", "- $6,183.47")
    kv(pdf, "Ending Balance (Mar 31):", "$14,987.41")
    pdf.ln(4)

    section_title(pdf, "TRANSACTION HISTORY - MARCH 2025")
    cols = [
        ("Date", 28, "L"),
        ("Description", 90, "L"),
        ("Withdrawals", 32, "R"),
        ("Deposits", 32, "R"),
        ("Balance", 35, "R"),
    ]
    table_header(pdf, cols)

    transactions = [
        ("03/01/2025", "Beginning Balance",         "",          "",          "$12,450.88"),
        ("03/03/2025", "ACH Direct Deposit - ACME PAYROLL",   "",  "$4,200.00", "$16,650.88"),
        ("03/04/2025", "Amazon.com Purchase",       "$234.99",   "",           "$16,415.89"),
        ("03/05/2025", "Con Edison Utility Payment","$142.50",   "",           "$16,273.39"),
        ("03/07/2025", "ATM Withdrawal - 5th Ave",  "$300.00",   "",           "$15,973.39"),
        ("03/10/2025", "Whole Foods Market",         "$87.62",    "",           "$15,885.77"),
        ("03/12/2025", "Netflix Subscription",       "$15.99",    "",           "$15,869.78"),
        ("03/14/2025", "Zelle Transfer - John Doe",  "$500.00",   "",           "$15,369.78"),
        ("03/15/2025", "ACH Direct Deposit - FREELANCE", "",    "$1,500.00",   "$16,869.78"),
        ("03/17/2025", "Verizon Wireless",           "$89.00",    "",           "$16,780.78"),
        ("03/18/2025", "Trader Joe's",               "$63.41",    "",           "$16,717.37"),
        ("03/20/2025", "Online Transfer to Savings", "$2,000.00", "",           "$14,717.37"),
        ("03/22/2025", "Spotify Premium",            "$10.99",    "",           "$14,706.38"),
        ("03/24/2025", "Duane Reade Pharmacy",       "$48.17",    "",           "$14,658.21"),
        ("03/25/2025", "ACH Direct Deposit - ACME PAYROLL",  "", "$3,020.00",  "$17,678.21"),
        ("03/26/2025", "Rent Payment - 456 Elm LLC", "$2,500.00", "",           "$15,178.21"),
        ("03/28/2025", "Target Stores",              "$191.30",   "",           "$14,986.91"),
        ("03/31/2025", "Interest Credit",            "",          "$0.50",      "$14,987.41"),
    ]

    for i, (date, desc, wd, dep, bal) in enumerate(transactions):
        table_row(pdf, [
            (date, 28, "L"), (desc, 90, "L"),
            (wd, 32, "R"), (dep, 32, "R"), (bal, 35, "R"),
        ], fill=(i % 2 == 0))

    # ── Page 2 ──
    pdf.add_page()
    section_title(pdf, "INTEREST & FEES SUMMARY")
    pdf.set_font("Helvetica", "", 9)
    kv(pdf, "Interest Earned (YTD):", "$1.42")
    kv(pdf, "Monthly Maintenance Fee:", "$0.00  (waived - balance above $5,000)")
    kv(pdf, "ATM Fees:", "$0.00  (in-network)")
    kv(pdf, "Overdraft Fees:", "$0.00")
    pdf.ln(4)

    section_title(pdf, "IMPORTANT NOTICES")
    pdf.set_font("Helvetica", "", 8)
    notices = [
        "Your account is enrolled in paperless statements. To opt out, visit fnbank.example/settings.",
        "FDIC Insured up to $250,000 per depositor.",
        "To report a lost or stolen card call 1-800-555-0101 immediately.",
        "Suspicious activity? Contact us at security@fnbank.example.",
    ]
    for notice in notices:
        pdf.multi_cell(0, 5, f"*  {notice}")
        pdf.ln(1)

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 7)
    pdf.set_text_color(120, 120, 120)
    pdf.multi_cell(0, 4,
        "This statement is provided for informational purposes only. "
        "Please review all transactions and notify us within 60 days of any discrepancies. "
        "First National Bank is a fictional entity created for software testing."
    )

    path = OUT_DIR / "bank_statement.pdf"
    pdf.output(str(path))
    return path


# ── 2. Invoice ─────────────────────────────────────────────────────────────────

def generate_invoice() -> Path:
    pdf = base_pdf()
    pdf.add_page()

    # Seller block (top-left)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(20, 100, 60)
    pdf.cell(100, 8, "ACME SOLUTIONS LLC", ln=False)

    # Invoice title (top-right)
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(40, 40, 40)
    pdf.cell(0, 8, "INVOICE", align="R", ln=True)
    pdf.set_text_color(0, 0, 0)

    pdf.set_font("Helvetica", "", 9)
    pdf.cell(100, 5, "789 Commerce Ave, Suite 400", ln=False)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, "", ln=True)

    pdf.cell(100, 5, "San Francisco, CA 94105", ln=False)
    pdf.cell(0, 5, "", ln=True)

    pdf.cell(100, 5, "EIN: 82-4561230", ln=False)
    pdf.cell(0, 5, "", ln=True)

    pdf.cell(100, 5, "billing@acmesolutions.example", ln=False)
    pdf.cell(0, 5, "", ln=True)
    pdf.ln(5)

    pdf.set_draw_color(20, 100, 60)
    pdf.set_line_width(0.6)
    pdf.line(20, pdf.get_y(), 190, pdf.get_y())
    pdf.ln(4)

    # Invoice meta
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(100, 6, "", ln=False)
    kv_right_pairs = [
        ("Invoice #:", "INV-2025-00189"),
        ("Invoice Date:", "March 15, 2025"),
        ("Due Date:", "April 14, 2025"),
        ("Payment Terms:", "Net 30"),
        ("Currency:", "USD"),
    ]
    for label, val in kv_right_pairs:
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(100, 6, "")
        pdf.cell(40, 6, label, align="R")
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(30, 6, val, align="R", ln=True)

    pdf.ln(4)

    # Bill To
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 6, "BILL TO:", ln=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, "Bright Future Startup Inc.", ln=True)
    pdf.cell(0, 5, "Attn: Accounts Payable", ln=True)
    pdf.cell(0, 5, "321 Innovation Drive, Austin, TX 78701", ln=True)
    pdf.cell(0, 5, "ap@brightfuture.example", ln=True)
    pdf.ln(5)

    # Line items
    section_title(pdf, "SERVICES RENDERED")
    cols = [
        ("Description", 90, "L"),
        ("Qty / Hrs", 25, "C"),
        ("Unit Price", 32, "R"),
        ("Amount", 30, "R"),
    ]
    table_header(pdf, cols)

    items = [
        ("Software Architecture Consulting", "40 hrs", "$185.00", "$7,400.00"),
        ("Backend API Development (FastAPI)", "60 hrs", "$165.00", "$9,900.00"),
        ("Database Schema Design & Migration", "12 hrs", "$175.00", "$2,100.00"),
        ("Code Review & QA Sessions", "8 hrs",  "$150.00", "$1,200.00"),
        ("Cloud Infrastructure Setup (AWS)",   "1 pkg",  "$1,500.00", "$1,500.00"),
        ("Technical Documentation",            "6 hrs",  "$120.00", "$720.00"),
    ]

    for i, (desc, qty, unit, total) in enumerate(items):
        table_row(pdf, [
            (desc, 90, "L"), (qty, 25, "C"), (unit, 32, "R"), (total, 30, "R"),
        ], fill=(i % 2 == 0))

    pdf.ln(4)

    # Totals
    def total_row(label: str, value: str, bold: bool = False) -> None:
        pdf.set_font("Helvetica", "B" if bold else "", 9)
        pdf.cell(147, 7, label, align="R")
        pdf.set_font("Helvetica", "B" if bold else "", 9)
        pdf.cell(30, 7, value, align="R", ln=True)

    total_row("Subtotal:", "$22,820.00")
    total_row("Discount (5% early-payment):", "- $1,141.00")
    total_row("Tax (CA Sales Tax 8.625%):", "$1,878.07")
    pdf.set_draw_color(20, 100, 60)
    pdf.set_line_width(0.4)
    pdf.line(120, pdf.get_y(), 190, pdf.get_y())
    pdf.ln(1)
    total_row("TOTAL DUE:", "$23,557.07", bold=True)
    pdf.ln(5)

    section_title(pdf, "PAYMENT INSTRUCTIONS")
    pdf.set_font("Helvetica", "", 9)
    kv(pdf, "Bank Name:", "Pacific Commerce Bank")
    kv(pdf, "Account Name:", "Acme Solutions LLC")
    kv(pdf, "Account Number:", "7823901045")
    kv(pdf, "Routing Number:", "121000248")
    kv(pdf, "Reference:", "INV-2025-00189")
    pdf.ln(3)
    pdf.set_font("Helvetica", "I", 8)
    pdf.cell(0, 5, "Please include invoice number in the payment reference. Late payments incur 1.5% monthly interest.", ln=True)

    path = OUT_DIR / "invoice.pdf"
    pdf.output(str(path))
    return path


# ── 3. Receipt ─────────────────────────────────────────────────────────────────

def generate_receipt() -> Path:
    # Narrow receipt format
    pdf = FPDF(unit="mm", format=(80, 200))
    pdf.set_auto_page_break(auto=False)
    pdf.add_page()
    pdf.set_margins(5, 5, 5)

    def center(text: str, size: int = 9, style: str = "") -> None:
        pdf.set_font("Courier", style, size)
        pdf.cell(0, 5, text, align="C", ln=True)

    def divider() -> None:
        pdf.set_font("Courier", "", 7)
        pdf.cell(0, 4, "-" * 38, ln=True)

    center("GREENLEAF MARKET", 11, "B")
    center("Organic & Natural Grocery", 8)
    center("88 Farmer's Way, Portland, OR 97201", 7)
    center("Tel: (503) 555-0177", 7)
    center("www.greenleafmarket.example", 7)
    divider()

    center("SALES RECEIPT", 9, "B")
    pdf.set_font("Courier", "", 8)
    pdf.cell(0, 5, "Date: April 15, 2025", ln=True)
    pdf.cell(0, 5, "Time: 11:42 AM", ln=True)
    pdf.cell(0, 5, "Receipt #: 20250415-00834", ln=True)
    pdf.cell(0, 5, "Cashier: Maria S.   Register: 03", ln=True)
    divider()

    pdf.set_font("Courier", "B", 8)
    pdf.cell(48, 5, "Item", ln=False)
    pdf.cell(0, 5, "Price", align="R", ln=True)
    divider()

    pdf.set_font("Courier", "", 8)
    items = [
        ("Organic Fuji Apples 2lb",    "$3.99"),
        ("Almond Milk Unsweetened 64z", "$4.49"),
        ("Sourdough Bread Loaf",        "$6.99"),
        ("Greek Yogurt Plain 32oz",     "$5.79"),
        ("Organic Baby Spinach 5oz",    "$3.49"),
        ("Free Range Eggs (12ct)",      "$6.29"),
        ("Sparkling Water 12pk",        "$8.99"),
        ("Organic Dark Chocolate 85%",  "$3.79"),
        ("Cold Brew Coffee 32oz",       "$7.49"),
        ("Kombucha Ginger Lemon 16oz",  "$4.29"),
    ]
    for name, price in items:
        pdf.cell(48, 5, name[:28], ln=False)
        pdf.cell(0, 5, price, align="R", ln=True)

    divider()
    def total_line(label: str, value: str, bold: bool = False) -> None:
        pdf.set_font("Courier", "B" if bold else "", 8)
        pdf.cell(40, 5, label, ln=False)
        pdf.cell(0, 5, value, align="R", ln=True)

    total_line("Subtotal:", "$55.60")
    total_line("OR Grocery Tax (0%):", "$0.00")
    total_line("Eco Bag Fee (2 bags):", "$0.10")
    divider()
    total_line("TOTAL:", "$55.70", bold=True)
    pdf.ln(2)
    pdf.set_font("Courier", "", 8)
    pdf.cell(0, 5, "Payment Method: VISA **** 7731", ln=True)
    pdf.cell(0, 5, "Auth Code: 048271", ln=True)
    divider()
    center("Member Points Earned: 55", 7)
    center("YTD Points Balance: 1,240", 7)
    divider()
    center("Thank you for shopping!", 8, "B")
    center("Refunds within 30 days with receipt.", 7)
    center("Survey: greenleafmarket.example/survey", 7)

    path = OUT_DIR / "receipt.pdf"
    pdf.output(str(path))
    return path


# ── 4. 1099-MISC Tax Document ──────────────────────────────────────────────────

def generate_tax_1099() -> Path:
    pdf = base_pdf()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(180, 30, 30)
    pdf.cell(0, 8, "FORM 1099-MISC - Tax Year 2024", ln=True)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(0, 5, "Miscellaneous Information  |  Copy B - For Recipient", ln=True)
    pdf.ln(2)
    pdf.set_draw_color(180, 30, 30)
    pdf.set_line_width(0.6)
    pdf.line(20, pdf.get_y(), 190, pdf.get_y())
    pdf.ln(4)

    # Payer info
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 5, "PAYER'S NAME, ADDRESS, AND TELEPHONE NUMBER", ln=True)
    pdf.set_font("Helvetica", "", 9)
    payer = [
        "Acme Solutions LLC",
        "789 Commerce Ave, Suite 400",
        "San Francisco, CA 94105",
        "Tel: (415) 555-0198",
    ]
    for line in payer:
        pdf.cell(0, 5, line, ln=True)
    pdf.ln(2)
    kv(pdf, "PAYER'S TIN (EIN):", "82-4561230")
    pdf.ln(4)

    # Recipient info
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 5, "RECIPIENT'S NAME", ln=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, "Robert T. Freelancer", ln=True)
    pdf.ln(1)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 5, "STREET ADDRESS (including apt. no.)", ln=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, "99 Contractor Blvd, Unit 5", ln=True)
    pdf.ln(1)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 5, "CITY OR TOWN, STATE OR PROVINCE, ZIP CODE", ln=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, "Austin, TX  78701", ln=True)
    pdf.ln(1)
    kv(pdf, "RECIPIENT'S TIN (SSN):", "***-**-6789")
    kv(pdf, "Account Number:", "ACME-2024-RF099")
    pdf.ln(5)

    section_title(pdf, "REPORTED AMOUNTS")
    pdf.set_font("Helvetica", "", 9)

    boxes = [
        ("Box 1 - Rents:", "$0.00"),
        ("Box 2 - Royalties:", "$0.00"),
        ("Box 3 - Other Income:", "$0.00"),
        ("Box 6 - Medical & Health Care Payments:", "$0.00"),
        ("Box 7 - Nonemployee Compensation:", "$47,250.00"),
        ("Box 10 - Gross Proceeds to Attorney:", "$0.00"),
        ("Box 16 - State Tax Withheld:", "$2,125.00"),
        ("Box 17 - State / Payer's State No.:", "TX / 82-4561230"),
        ("Box 18 - State Income:", "$47,250.00"),
    ]
    for label, value in boxes:
        kv(pdf, label, value)

    pdf.ln(5)
    section_title(pdf, "IMPORTANT TAX INFORMATION")
    pdf.set_font("Helvetica", "", 8)
    notes = [
        "You must report this income on your federal tax return (Form 1040, Schedule C or Line 8).",
        "If self-employed, you may owe self-employment tax. See Schedule SE (Form 1040).",
        "Federal income tax was NOT withheld. You may need to make estimated tax payments.",
        "Backup Withholding: None was withheld for this payer.",
        "This form was furnished to you and the IRS by the payer listed above.",
    ]
    for note in notes:
        pdf.multi_cell(0, 5, f"*  {note}")
        pdf.ln(1)

    pdf.ln(3)
    pdf.set_font("Helvetica", "I", 7)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(0, 4, "This is a fictional 1099-MISC generated for OCR software testing purposes only.", ln=True)
    pdf.cell(0, 4, "Not a valid IRS document. Do not file with the IRS.", ln=True)

    path = OUT_DIR / "tax_1099.pdf"
    pdf.output(str(path))
    return path


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    docs = [
        ("Bank Statement", generate_bank_statement),
        ("Invoice",        generate_invoice),
        ("Receipt",        generate_receipt),
        ("Tax 1099-MISC",  generate_tax_1099),
    ]
    print(f"Writing mock documents to: {OUT_DIR}/\n")
    for name, fn in docs:
        path = fn()
        print(f"  ✓  {name:20s}  →  {path.name}")
    print("\nDone.")

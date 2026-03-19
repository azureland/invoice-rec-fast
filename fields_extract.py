"""Regex-based invoice field extraction."""
import re


def extract_fields(text: str) -> dict:
    """Extract structured fields from text using regex.

    Returns dict with: amount, currency, invoice_no, date, invoice_period.
    """
    return {
        "amount": _extract_amount(text),
        "currency": _extract_currency(text),
        "invoice_no": _extract_invoice_no(text),
        "date": _extract_date(text),
        "invoice_period": _extract_invoice_period(text),
    }


def _extract_amount(text: str) -> str | None:
    # Priority 1: explicit "Amount Due" in any language
    m = re.search(
        r"(?:Amount\s*Due|Montant\s*(?:de la facture\s*)?(?:dû|Total à Payer)|Importe\s*(?:de factura\s*)?(?:adeudado|Total a Pagar)|Należna\s+kwota|Całkowita\s+kwota)\s*\n?\s*([\d.,]+)\s*[A-Z]{3}",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1).replace(",", ".").replace(" ", "")

    # Priority 2: "Total Amount Due" / "Montant Total" as standalone line
    m = re.search(
        r"(?:Total|Montant|Importe|Całkowita)\s+Amount\s+Due\s*\n?\s*([\d.,]+)\s*[A-Z]{3}",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1).replace(",", ".").replace(" ", "")

    # Priority 3: line ending with "à Payer" / "a Pagar"
    m = re.search(
        r"(?:Total\s+)?(?:Montant\s+)?(?:Importe\s+)?Total\s+(?:à\s+Payer|a\s+Pagar)\s*\n?\s*([\d.,]+)\s*[A-Z]{3}",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1).replace(",", ".").replace(" ", "")

    # Priority 4: Suma / Subtotal
    m = re.search(r"(?:Subtotal|Suma)\s+częściowa[^\n]*\n\s*([\d.,]+)\s+[A-Z]{3}", text, re.IGNORECASE)
    if m:
        return m.group(1).replace(",", ".").replace(" ", "")

    return None


def _extract_currency(text: str) -> str | None:
    # Known currency codes only
    currencies = "USD|EUR|GBP|CNY|AUD|JPY|CAD|INR|BRL|PLN|SEK|CHF|MXN|KRW|NOK|DKK|NZD|SGD|HKD|TWD|THB|MYR|IDR|PHP|ZAR|RUB|TRY|AED|SAR"

    # Pattern 1: "Invoice Currency" / "Devise de facturation" / "Moneda de la factura" / "Waluta faktury"
    m = re.search(rf"(?:Invoice|Devise|Moneda|Waluta)\s+(?:Currency|de facturation|de la factura|faktury)?\s*:?\s*({currencies})", text, re.IGNORECASE)
    if m:
        return m.group(1).upper()

    # Pattern 2: currency code next to an amount
    m = re.search(rf"[\d.,]+\s+({currencies})\b", text, re.IGNORECASE)
    if m:
        return m.group(1).upper()

    return None


def _extract_invoice_no(text: str) -> str | None:
    # Newline format: "Invoice Number\nXXXXX" or "Numéro de facture\nXXXXX"
    m = re.search(r"(?:Invoice\s+Number|Numéro\s+de\s+facture|Número\s+de\s+factura|Numer\s+faktury)\s*\n\s*(?:\xa0\s*)?([A-Za-z0-9][\w\-]{4,})", text, re.IGNORECASE)
    if m:
        return m.group(1)
    # Same-line format: "Numer faktury: XXXXX"
    m = re.search(r"(?:Numer\s+faktury|Invoice\s+Number|Numéro\s+de\s+facture)\s*:\s*([A-Za-z0-9][\w\-]{4,})", text, re.IGNORECASE)
    if m:
        return m.group(1)
    return None


def _extract_date(text: str) -> str | None:
    # Newline format - numeric: "Invoice Date\n02-01-2026" or "Date de facturation\n02-01-2026"
    m = re.search(
        r"(?:Invoice|Date|Data|Fecha)\s*(?:Date|de facturation|de la factura|de factura|faktury)?\s*\n\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1)
    # Newline format - month name: "01-Jan-2026"
    m = re.search(
        r"(?:Invoice|Date|Data|Fecha)\s*(?:Date|de facturation|de la factura|de factura|faktury)?\s*\n\s*(\d{1,2}[-\s]\w{3}[-\s]\d{2,4})",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1)
    # Same-line format: "Data faktury: 02-01-2026"
    m = re.search(
        r"(?:Date|Data|Fecha)\s*(?:de\s+(?:facturation|factura|la factura)|faktury)?\s*:\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1)
    return None


def _extract_invoice_period(text: str) -> str | None:
    # Newline format with numeric dates
    m = re.search(
        r"(?:Invoice|Période|Periodo|Okres|Date)\s*(?:Period|de facturation|de facturación|faktury)?\s*\n\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\s*[-–]\s*\d{1,2}[-/]\d{1,2}[-/]\d{2,4})",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1).strip()
    # Newline format with month names: "31-Dec-2025 - 01-Jan-2026"
    m = re.search(
        r"(?:Invoice|Période|Periodo|Okres|Date)\s*(?:Period|de facturation|de facturación|faktury)?\s*\n\s*(\d{1,2}[-\s]\w{3}[-\s]\d{2,4}\s*[-–]\s*\d{1,2}[-\s]\w{3}[-\s]\d{2,4})",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1).strip()
    # Same-line format: "Okres faktury: 17-12-2025 do 01-01-2026"
    m = re.search(
        r"(?:Period|Période|Periodo|Okres)\s*(?:de\s+factur(?:ation|ación)|faktury)?\s*:\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\s*(?:[-–do]+\s*)\d{1,2}[-/]\d{1,2}[-/]\d{2,4})",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1).strip().replace(" do ", " - ")
    return None

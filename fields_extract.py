"""Regex-based invoice field extraction (multilingual)."""
import re


def extract_fields(text: str) -> dict:
    return {
        "amount": _extract_amount(text),
        "currency": _extract_currency(text),
        "invoice_no": _extract_invoice_no(text),
        "date": _extract_date(text),
        "invoice_period": _extract_invoice_period(text),
    }


def _extract_amount(text: str) -> str | None:
    patterns = [
        # EN: Total Amount Due / Invoice Amount Due / Amount Due
        r"(?:Total|Invoice)\s*Amount\s*Due\s*\n\s*([\d.,]+)\s*[A-Z]{3}",
        r"Amount\s*Due\s*\n\s*([\d.,]+)\s*[A-Z]{3}",
        # FR: Montant Total à Payer / Montant de la facture dû
        r"Montant\s+Total\s+à\s+Payer\s*\n\s*([\d.,]+)\s*[A-Z]{3}",
        r"Montant\s+de\s+la\s+facture\s+dû\s*\n\s*([\d.,]+)\s*[A-Z]{3}",
        # ES: Importe Total a Pagar / Importe de factura adeudado
        r"Importe\s+Total\s+a\s+Pagar\s*\n\s*([\d.,]+)\s*[A-Z]{3}",
        r"Importe\s+de\s+factura\s+adeudado\s*\n\s*([\d.,]+)\s*[A-Z]{3}",
        # IT: Importo Totale Dovuto / Importo della fattura dovuto / Importo Fatturato Dovuto
        r"Importo\s+(?:Totale|della\s+fattura|Fatturato)\s+Dovuto\s*\n\s*([\d.,]+)\s*[A-Z]{3}",
        # IT: Importo Totale (Tasse Incluse) on same line
        r"Importo\s+Totale\s*\n\s*([\d.,]+)\s*[A-Z]{3}",
        # DE: Fälliger Gesamtbetrag / Fälliger Rechnungsbetrag
        r"Fälliger\s+(?:Gesamt|Rechnungs)betrag\s*\n\s*([\d.,]+)\s*[A-Z]{3}",
        # PL: Należna kwota / Całkowita kwota
        r"Należna\s+kwota\s*\n\s*([\d.,]+)\s*[A-Z]{3}",
        r"Całkowita\s+kwota[^\n]*\n\s*([\d.,]+)\s*[A-Z]{3}",
        # Generic: Suma / Subtotal
        r"(?:Suma|Subtotal|Totale)\s+(?:częściowa|parziale|Parziale)[^\n]*\n\s*([\d.,]+)\s+[A-Z]{3}",
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return m.group(1).replace(",", ".").replace(" ", "")
    return None


def _extract_currency(text: str) -> str | None:
    currencies = "USD|EUR|GBP|CNY|AUD|JPY|CAD|INR|BRL|PLN|SEK|CHF|MXN|KRW|NOK|DKK|NZD|SGD|HKD|TWD|THB|MYR|IDR|PHP|ZAR|RUB|TRY|AED|SAR"

    # Explicit currency field
    m = re.search(
        rf"(?:Invoice|Devise|Moneda|Waluta|Valuta|Währung)\s+(?:Currency|de facturation|de la factura|faktury|della fattura|der Rechnung)?\s*:?\s*({currencies})",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1).upper()

    # Currency next to amount
    m = re.search(rf"[\d.,]+\s+({currencies})\b", text, re.IGNORECASE)
    if m:
        return m.group(1).upper()

    return None


def _extract_invoice_no(text: str) -> str | None:
    patterns = [
        # Newline format
        r"Invoice\s+Number\s*\n\s*(?:\xa0\s*)?([A-Za-z0-9][\w\-]{4,})",
        r"Numéro\s+de\s+facture\s*\n\s*(?:\xa0\s*)?([A-Za-z0-9][\w\-]{4,})",
        r"Número\s+de\s+factura\s*\n\s*(?:\xa0\s*)?([A-Za-z0-9][\w\-]{4,})",
        r"Numero\s+della\s+fattura\s*\n\s*(?:\xa0\s*)?([A-Za-z0-9][\w\-]{4,})",
        r"Nummer\s+der\s+Rechnung\s*\n\s*(?:\xa0\s*)?([A-Za-z0-9][\w\-]{4,})",
        # Same-line with colon
        r"(?:Numero|Numéro|Número|Numer)\s+(?:Di\s+)?(?:Fattura|facture|factura|faktury)\s*:\s*([A-Za-z0-9][\w\-]{4,})",
        r"Invoice\s+Number\s*:\s*([A-Za-z0-9][\w\-]{4,})",
        r"(?:Nummer\s+der\s+)?Rechnung(?:snummer)?\s*:\s*([A-Za-z0-9][\w\-]{4,})",
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return m.group(1)
    return None


def _extract_date(text: str) -> str | None:
    patterns = [
        # Newline format - numeric
        r"(?:Invoice\s+Date|Date\s+de\s+facturation|Fecha\s+de\s+la\s+factura|Data\s+della\s+fattura|Datum\s+der\s+Rechnung)\s*\n\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})",
        # Newline format - month name
        r"(?:Invoice\s+Date|Date\s+de\s+facturation|Fecha\s+de\s+la\s+factura|Data\s+della\s+fattura|Datum\s+der\s+Rechnung)\s*\n\s*(\d{1,2}[-\s]\w{3}[-\s]\d{2,4})",
        # Same-line with colon
        r"(?:Data|Date|Fecha|Datum)\s+(?:Della?\s+)?(?:Fattura|facturation|factura|Rechnung|faktury)\s*:\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})",
        r"Invoice\s+Date\s*:\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})",
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return m.group(1)
    return None


def _extract_invoice_period(text: str) -> str | None:
    patterns = [
        # Newline numeric range
        r"(?:Invoice\s+Period|Période\s+de\s+facturation|Periodo\s+della\s+fattura|Rechnungszeitraum|Periodo\s+de\s+facturación|Okres\s+faktury)\s*\n\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\s*[-–]\s*\d{1,2}[-/]\d{1,2}[-/]\d{2,4})",
        # Newline month name range
        r"(?:Invoice\s+Period|Période\s+de\s+facturation|Periodo\s+della\s+fattura|Rechnungszeitraum|Periodo\s+de\s+facturación)\s*\n\s*(\d{1,2}[-\s]\w{3}[-\s]\d{2,4}\s*[-–]\s*\d{1,2}[-\s]\w{3}[-\s]\d{2,4})",
        # Same-line colon: "Periodo Della Fattura: 01-01-2026 al 02-02-2026"
        r"(?:Periodo|Période|Period|Rechnungszeitraum|Okres)\s+(?:Della?\s+)?(?:Fattura|facturation|Rechnung|faktury)\s*:\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\s*(?:[-–al]+\s*)\d{1,2}[-/]\d{1,2}[-/]\d{2,4})",
        # Polish same-line: "Okres faktury: 17-12-2025 do 01-01-2026"
        r"Okres\s+faktury\s*:\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\s*(?:[-–do]+\s*)\d{1,2}[-/]\d{1,2}[-/]\d{2,4})",
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            result = m.group(1).strip()
            return result.replace(" do ", " - ").replace(" al ", " - ")
    return None

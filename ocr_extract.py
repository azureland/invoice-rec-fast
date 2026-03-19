"""PDF text extraction using PyMuPDF (no OCR needed for native PDFs)."""
import fitz


def extract_text_from_pdf(pdf_path: str, pages: int = 1) -> str:
    """Extract text from PDF using PyMuPDF.

    Args:
        pdf_path: Path to the PDF file.
        pages: Number of pages to extract (0 = all pages).

    Returns:
        Extracted text as a single string.
    """
    doc = fitz.open(pdf_path)
    texts = []
    page_count = len(doc) if pages == 0 else min(pages, len(doc))
    for i in range(page_count):
        text = doc[i].get_text("text")
        if text.strip():
            texts.append(text.strip())
    doc.close()
    return "\n\n".join(texts)


def has_embedded_text(pdf_path: str) -> bool:
    """Check if PDF has embedded text (not scanned)."""
    doc = fitz.open(pdf_path)
    has_text = len(doc[0].get_text("text").strip()) > 50
    doc.close()
    return has_text

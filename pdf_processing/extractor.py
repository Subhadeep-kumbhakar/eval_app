import logging
import os

import pymupdf as fitz

logger = logging.getLogger("eval_app.pdf.extractor")


def extract_text_from_pdf(pdf_path: str, max_pages: int = 100, raise_errors: bool = False) -> str:
    """Ultra-fast C-accelerated PDF text extraction.
    Extracts text from hundreds of pages in under 2 seconds.

    With raise_errors=True a missing, corrupt or encrypted file raises instead of
    returning "", so callers can report the real cause.
    """
    if not os.path.exists(pdf_path):
        if raise_errors:
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        logger.warning("PDF file not found: %s", pdf_path)
        return ""

    text_chunks = []
    try:
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        pages_to_read = min(total_pages, max_pages)

        for page_num in range(pages_to_read):
            page = doc.load_page(page_num)
            page_text = page.get_text("text")
            if page_text:
                text_chunks.append(page_text)

        doc.close()
        return "\n".join(text_chunks)
    except Exception as e:
        logger.warning("PDF text extraction failed for %s: %s", pdf_path, e, exc_info=True)
        if raise_errors:
            raise
        return ""
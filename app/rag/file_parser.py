import io
import logging

from app.shared import settings

logger = logging.getLogger(__name__)


def extract_text(filename: str, content: bytes) -> str:
    """
    Returns: plain text extracted from the file.
    Raises ValueError for unsupported, unreadable or over-limit files.
    """
    lower = (filename or "").lower()

    if lower.endswith(".txt"):
        text = content.decode("utf-8", errors="replace")
    elif lower.endswith(".pdf"):
        text = _read(_extract_pdf, content, "PDF")
    elif lower.endswith(".docx"):
        text = _read(_extract_docx, content, "DOCX")
    else:
        raise ValueError(f"Unsupported file type: {filename}. Use .txt, .pdf, or .docx.")

    if len(text) > settings.MAX_TEXT_CHARS:
        raise ValueError(f"Extracted text is over the {settings.MAX_TEXT_CHARS:,} character limit.")
    return text


def _read(extractor, content: bytes, kind: str) -> str:
    try:
        return extractor(content)
    except ValueError:
        raise
    except Exception as e:
        logger.warning("Could not parse %s upload (%s)", kind, type(e).__name__)
        raise ValueError(f"Could not read this {kind}; it may be corrupted, encrypted or not a {kind}.")


def _extract_pdf(content: bytes) -> str:
    import pymupdf
    text_parts = []
    with pymupdf.open(stream=content, filetype="pdf") as doc:
        if doc.page_count > settings.MAX_PDF_PAGES:
            raise ValueError(f"PDF has {doc.page_count} pages; the limit is {settings.MAX_PDF_PAGES}.")
        for page in doc:
            text_parts.append(page.get_text())
    return "\n".join(text_parts)


def _extract_docx(content: bytes) -> str:
    import docx
    document = docx.Document(io.BytesIO(content))
    return "\n".join(p.text for p in document.paragraphs)

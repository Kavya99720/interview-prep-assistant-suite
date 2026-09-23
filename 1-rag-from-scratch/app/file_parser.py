"""
Extracts plain text from uploaded files so it can be ingested into RAG.
Supports .txt, .pdf, .docx.
"""
import io


def extract_text(filename: str, content: bytes) -> str:
    """
    Returns: plain text extracted from the file.
    Raises ValueError for unsupported file types.
    """
    lower = filename.lower()

    if lower.endswith(".txt"):
        return content.decode("utf-8", errors="replace")

    if lower.endswith(".pdf"):
        return _extract_pdf(content)

    if lower.endswith(".docx"):
        return _extract_docx(content)

    raise ValueError(f"Unsupported file type: {filename}. Use .txt, .pdf, or .docx.")


def _extract_pdf(content: bytes) -> str:
    import pymupdf
    text_parts = []
    with pymupdf.open(stream=content, filetype="pdf") as doc:
        for page in doc:
            text_parts.append(page.get_text())
    return "\n".join(text_parts)


def _extract_docx(content: bytes) -> str:
    import docx
    document = docx.Document(io.BytesIO(content))
    return "\n".join(p.text for p in document.paragraphs)

"""
Step: Split Documents into Retrieval Chunks
Fixed-size word windows with overlap so facts near a boundary aren't lost.
"""


def chunk_document(text: str, chunk_size: int, overlap: int) -> list[str]:
    """
    Returns: normalized overlapping text chunks

    - text: raw document text
    - chunk_size: max words per chunk (1-1000)
    - overlap: words shared between consecutive chunks (0 <= overlap < chunk_size)
    """
    words = text.split()  # normalize whitespace
    if not words:
        return []

    step = chunk_size - overlap
    chunks = []
    i = 0
    n = len(words)

    while i < n:
        chunk_words = words[i:i + chunk_size]
        chunks.append(" ".join(chunk_words))
        if i + chunk_size >= n:
            break
        i += step

    return chunks

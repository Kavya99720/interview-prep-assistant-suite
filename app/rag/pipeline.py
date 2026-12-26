import re
import threading

from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np

from app.shared import settings
from app.rag.chunking import chunk_document
from app.rag.retrieval import retrieve_top_k
from app.rag.context import build_grounded_context
from app.rag.citation import validate_citations
from app.rag.evaluation import recall_at_k
from app.rag.generation import FALLBACK_MODE, generate_answer

_STORE = {"chunks": [], "vectorizer": None}
_LOCK = threading.RLock()


class IngestError(ValueError):
    """The document or chunking settings cannot be indexed."""


class NothingIngestedError(RuntimeError):
    """An operation needs documents but the store is empty."""


def reset_store():
    with _LOCK:
        _STORE["chunks"] = []
        _STORE["vectorizer"] = None


def _fit_and_embed(chunk_texts):
    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform(chunk_texts).toarray()
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1
    matrix = matrix / norms
    return vectorizer, matrix


def _id_prefix(source: str, taken: set) -> str:
    """Citation-safe prefix for chunk ids that no other source is using."""
    prefix = re.sub(r"[^A-Za-z0-9_-]", "-", source)
    # The citation pattern requires an id to start with a letter or digit.
    if not re.match(r"[A-Za-z0-9]", prefix):
        prefix = "doc" + prefix
    candidate, n = prefix, 2
    while candidate in taken:
        candidate = f"{prefix}_{n}"
        n += 1
    return candidate


def ingest_document(text: str, source: str, chunk_size: int = 120, overlap: int = 20):
    """Index a document. Re-ingesting a source replaces its earlier chunks."""
    if chunk_size < 1 or not 0 <= overlap < chunk_size:
        raise IngestError("chunk_size must be at least 1 and overlap must be between 0 and chunk_size - 1.")
    chunk_texts = chunk_document(text, chunk_size, overlap)
    if not chunk_texts:
        raise IngestError("No text to index.")

    with _LOCK:
        kept = [dict(c) for c in _STORE["chunks"] if c["source"] != source]
        replaced = len(_STORE["chunks"]) - len(kept)
        prefix = _id_prefix(source, {c["id"].rsplit("-", 1)[0] for c in kept})
        chunks = [
            {"id": f"{prefix}-{i+1}", "text": t, "source": source}
            for i, t in enumerate(chunk_texts)
        ]
        all_chunks = kept + chunks
        try:
            vectorizer, matrix = _fit_and_embed([c["text"] for c in all_chunks])
        except ValueError:
            raise IngestError("The text has no indexable words (only stop words or punctuation).")
        for chunk, vec in zip(all_chunks, matrix):
            chunk["embedding"] = vec.tolist()
        _STORE["chunks"] = all_chunks
        _STORE["vectorizer"] = vectorizer

    return {
        "source": source,
        "chunks_added": len(chunks),
        "chunks_replaced": replaced,
        "total_chunks": len(all_chunks),
    }


def rank(question: str, k: int) -> list:
    """Top-k chunks with scores, before the relevance threshold is applied."""
    with _LOCK:
        if not _STORE["chunks"]:
            return []
        query_vec = _STORE["vectorizer"].transform([question]).toarray()[0]
        norm = np.linalg.norm(query_vec)
        if norm > 0:
            query_vec = query_vec / norm
        return retrieve_top_k(query_vec.tolist(), _STORE["chunks"], k)


def search(question: str, k: int) -> list:
    """Top-k chunks at or above the relevance threshold, best first. No LLM involved."""
    return [c for c in rank(question, k) if c["score"] >= settings.RELEVANCE_THRESHOLD]


def chunk_count() -> int:
    with _LOCK:
        return len(_STORE["chunks"])


def all_chunk_texts() -> list:
    """The text of every indexed chunk, in ingestion order."""
    with _LOCK:
        return [c["text"] for c in _STORE["chunks"]]


def query(question: str, k: int = 3, max_words: int = 150):
    if not _STORE["chunks"]:
        return {
            "answer": "No documents have been ingested yet.",
            "citations": [],
            "context": "",
            "retrieved": [],
            "mode": FALLBACK_MODE,
        }

    ranked = search(question, k)
    context = build_grounded_context(ranked, max_words)
    citation_map = {c["id"]: c for c in ranked}

    draft_answer, mode = generate_answer(question, context, citation_map)
    validated = validate_citations(draft_answer, [c["id"] for c in ranked])

    return {
        "answer": validated["answer"],
        "citations": validated["citations"],
        "context": context,
        "retrieved": [{"id": c["id"], "score": round(c["score"], 4)} for c in ranked],
        "mode": mode,
    }


def list_sources() -> list[str]:
    seen = []
    for chunk in _STORE["chunks"]:
        if chunk["source"] not in seen:
            seen.append(chunk["source"])
    return seen


def evaluate(question: str, expected_ids: list[str], k: int = 3):
    if not _STORE["chunks"]:
        raise NothingIngestedError("No documents have been ingested yet; ingest something before evaluating.")
    retrieved_ids = [c["id"] for c in rank(question, k)]
    score = recall_at_k(retrieved_ids, expected_ids, k)
    return {"recall_at_k": score, "retrieved_ids": retrieved_ids}

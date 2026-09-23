"""
Combines the 6 verified primitives into an ingest + query pipeline.

Uses TF-IDF-backed embeddings for retrieval, chosen deliberately over
a hashing-trick + embed_chunks() approach that was tried and measured
to perform worse (see TESTING_NOTES.md) - TF-IDF's word-weighting
gives much better retrieval discrimination and correct out-of-scope
abstention than averaging random per-word hash vectors. app/embeddings.py
(masked mean pooling) is still fully implemented and verified against
TensorTonic's own test cases; it's just not the embedding path used
live, since it measurably underperformed here.
"""
import re
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np

from app.chunking import chunk_document
from app.retrieval import retrieve_top_k
from app.context import build_grounded_context
from app.citation import validate_citations
from app.evaluation import recall_at_k
from app.generation import generate_answer

_STORE = {"chunks": [], "vectorizer": None}


def reset_store():
    _STORE["chunks"] = []
    _STORE["vectorizer"] = None


def _fit_and_embed(chunk_texts):
    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform(chunk_texts).toarray()
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1
    matrix = matrix / norms
    return vectorizer, matrix


def ingest_document(text: str, source: str, chunk_size: int = 120, overlap: int = 20):
    chunk_texts = chunk_document(text, chunk_size, overlap)
    safe_source = re.sub(r"[^A-Za-z0-9_-]", "-", source)
    chunks = [
        {"id": f"{safe_source}-{i+1}", "text": t, "source": source}
        for i, t in enumerate(chunk_texts)
    ]
    all_chunks = _STORE["chunks"] + chunks
    all_texts = [c["text"] for c in all_chunks]
    vectorizer, matrix = _fit_and_embed(all_texts)
    for chunk, vec in zip(all_chunks, matrix):
        chunk["embedding"] = vec.tolist()
    _STORE["chunks"] = all_chunks
    _STORE["vectorizer"] = vectorizer
    return {"source": source, "chunks_added": len(chunks), "total_chunks": len(all_chunks)}


def query(question: str, k: int = 3, max_words: int = 150):
    if not _STORE["chunks"]:
        return {"answer": "No documents have been ingested yet.", "citations": [], "retrieved": []}

    query_vec = _STORE["vectorizer"].transform([question]).toarray()[0]
    norm = np.linalg.norm(query_vec)
    if norm > 0:
        query_vec = query_vec / norm

    ranked = retrieve_top_k(query_vec.tolist(), _STORE["chunks"], k)
    RELEVANCE_THRESHOLD = 0.05
    ranked = [c for c in ranked if c["score"] >= RELEVANCE_THRESHOLD]
    context = build_grounded_context(ranked, max_words)
    citation_map = {c["id"]: c for c in ranked}

    draft_answer = generate_answer(question, context, citation_map)
    validated = validate_citations(draft_answer, [c["id"] for c in ranked])

    return {
        "answer": validated["answer"],
        "citations": validated["citations"],
        "context": context,
        "retrieved": [{"id": c["id"], "score": round(c["score"], 4)} for c in ranked],
    }


def list_sources() -> list[str]:
    seen = []
    for chunk in _STORE["chunks"]:
        if chunk["source"] not in seen:
            seen.append(chunk["source"])
    return seen


def evaluate(question: str, expected_ids: list[str], k: int = 3):
    query_vec = _STORE["vectorizer"].transform([question]).toarray()[0]
    norm = np.linalg.norm(query_vec)
    if norm > 0:
        query_vec = query_vec / norm
    ranked = retrieve_top_k(query_vec.tolist(), _STORE["chunks"], k)
    retrieved_ids = [c["id"] for c in ranked]
    score = recall_at_k(retrieved_ids, expected_ids, k)
    return {"recall_at_k": score, "retrieved_ids": retrieved_ids}

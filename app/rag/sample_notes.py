"""A few short, generic interview-prep notes for trying the system without uploads.

General study advice only. Loading is explicit: the HTTP app
does it when LOAD_SAMPLE_NOTES=true, and the stdio MCP server does it unless
LOAD_SAMPLE_NOTES=false (it runs in its own process, so it starts empty).
"""
import os

from app.rag import pipeline

SAMPLE_NOTES = {
    "sample-dsa": (
        "Binary search runs in O(log n). Hash maps give O(1) average lookup. "
        "Review sorting algorithms and their time complexities before interviews."
    ),
    "sample-behavioral": (
        "Use the STAR method: Situation, Task, Action, Result. "
        "Prepare 3-4 stories covering conflict, leadership, and failure."
    ),
    "sample-resume": (
        "Keep resume to one page as a fresher. Use action verbs and quantify impact "
        "wherever possible (for example, reduced processing time by 40%)."
    ),
}


def load_sample_notes() -> int:
    """Indexes the sample notes if the store is empty. Returns the chunks added."""
    if pipeline.chunk_count() > 0:
        return 0
    added = 0
    for source, text in SAMPLE_NOTES.items():
        added += pipeline.ingest_document(text, source)["chunks_added"]
    return added


def env_flag(name: str, default: bool) -> bool:
    value = os.getenv(name, "").strip().lower()
    if not value:
        return default
    return value == "true"

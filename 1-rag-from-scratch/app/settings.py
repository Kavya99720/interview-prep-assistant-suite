"""Tunable limits for the RAG service."""

# Chunks scoring below this cosine similarity are dropped. eval/run_eval.py
# measures the effect of this value.
RELEVANCE_THRESHOLD = 0.05

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
UPLOAD_READ_CHUNK_BYTES = 64 * 1024
MAX_PDF_PAGES = 100
MAX_TEXT_CHARS = 500_000

LLM_TIMEOUT_SECONDS = 20.0
LLM_MAX_RETRIES = 1

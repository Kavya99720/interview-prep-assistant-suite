"""Tunable limits shared by the RAG, agent and MCP parts."""

# --- RAG ---------------------------------------------------------------
# Chunks scoring below this cosine similarity are dropped. eval/rag/run_eval.py
# measures the effect of this value.
RELEVANCE_THRESHOLD = 0.05

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
UPLOAD_READ_CHUNK_BYTES = 64 * 1024
MAX_PDF_PAGES = 100
MAX_TEXT_CHARS = 500_000

# --- LLM calls (RAG answers and agent steps) -------------------------------
LLM_TIMEOUT_SECONDS = 20.0
LLM_MAX_RETRIES = 1

# --- Agent -----------------------------------------------------------------
MAX_STEPS_LIMIT = 8

# --- Notes search (the MCP search_notes tool and the agent tool that uses it)
NOTES_SEARCH_K = 3

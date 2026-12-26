# RAG from Scratch - Interview Prep Assistant

A retrieval-augmented generation pipeline built from scratch: chunking, cosine-similarity retrieval, grounded context building, citation validation, and recall@k evaluation. Answers come from an LLM (Groq) when a key is set, or an extractive fallback (the top chunk, quoted) otherwise.

Upload prep notes (PDF, DOCX, or plain text) and ask questions. Answers cite the source chunk, or the system says it doesn't know. Citation checking confirms that a cited id was retrieved, not that the answer is correct.

## Running it

    pip install -r requirements.txt

Copy .env.example to .env. Set RAG_API_KEY to a long random value, or set ALLOW_NO_AUTH=true for local use. For LLM answers also add a Groq API key.

    uvicorn app.main:app --reload

Open http://127.0.0.1:8000/ for the UI, or /docs for the Swagger view. The UI has a field for the API key.

## API key

Routes under /api/rag/ need the header X-API-Key unless ALLOW_NO_AUTH=true. With no key configured and ALLOW_NO_AUTH unset, they all return 401. "/", "/api/status" and the Swagger pages do not need a key. This is one shared secret, not user accounts: everyone with the key sees the same documents.

## Endpoints

- POST /api/rag/ingest - chunk, embed, and store raw text
- POST /api/rag/upload - upload a .txt/.pdf/.docx file
- GET /api/rag/sources - list ingested sources
- POST /api/rag/query - ask a question
- POST /api/rag/evaluate - recall@k on retrieval (409 if nothing is ingested)

Ingesting a source name again replaces its earlier chunks.

## Limits

| Limit | Value | Error |
|---|---|---|
| Upload size | 5 MB | 413 |
| PDF pages | 100 | 400 |
| Extracted or pasted text | 500,000 characters | 400 (upload), 422 (paste) |

The 5 MB check happens in the handler, after the web framework has already received and spooled the request; put a body-size limit on a reverse proxy for a real deployment. Parsing has no time or memory limit, so a hostile compressed DOCX could still use a lot of memory.

## LLM behaviour

The query response has a "mode" field: "llm" or "extractive_fallback". The Groq client uses a 20-second timeout and one retry. A failed call is logged with the exception type only. Retrieved text is sent between delimiters with an instruction to treat it as data; this lowers prompt-injection risk but does not remove it.

## Tests

    python -m pytest -q

Tests never call a real LLM. See TESTING_NOTES.md for bugs found while building this.

## Evaluation

Retrieval only, no LLM. Six fictional documents and 30 questions (15 dev, 15 heldout).

    python -m eval.run_eval --split dev
    python -m eval.run_eval --split heldout --confirm-final --min-score <chosen from dev>

Reports are written to eval/results/. Choose the threshold from dev, then set RELEVANCE_THRESHOLD in app/settings.py.

### Measured results

TF-IDF retrieval only, no LLM. 6 documents, 12 chunks, 15 questions per split, threshold 0.05. Copied from eval/results/dev.md and heldout.md. Random-ranking expectation in brackets.

| Measure | Dev | Heldout |
|---|---|---|
| hit@1 | 0.833 (0.090) | 0.750 (0.097) |
| hit@3 | 1.000 (0.267) | 1.000 (0.284) |
| MRR | 0.917 (0.269) | 0.861 (0.279) |
| Unanswerable questions rejected by the threshold | 1/3 | 1/3 |
| Answerable questions wrongly rejected | 0/12 | 0/12 |

The threshold is a weak guard: unanswerable questions that share words with the notes still retrieve chunks. Neither the model's "I don't know" nor the citation check is measured, and the LLM mode is not yet run.

## Code layout

app/ folder contains:
- chunking.py - word-based chunking with overlap
- embeddings.py - masked mean pooling and L2 normalize (teaching primitive, unused by the pipeline)
- retrieval.py - cosine similarity, top-k
- context.py - grounded context within a word budget
- citation.py - rejects answers citing unsupported ids
- evaluation.py - recall@k
- generation.py - LLM answer generation plus fallback
- file_parser.py - pulls text out of pdf/docx/txt uploads
- pipeline.py - wires retrieval, context, citation and generation together
- settings.py - limits and the relevance threshold
- auth.py - API key check
- main.py - FastAPI app
- static/index.html - the web UI

The live pipeline uses TF-IDF vectors. embeddings.py has unit tests but nothing in the pipeline calls it, and no comparison between the two has been measured here.

Storage is in memory: everything is lost on restart.

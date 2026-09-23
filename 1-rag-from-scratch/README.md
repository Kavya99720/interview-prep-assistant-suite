# RAG from Scratch - Interview Prep Assistant

A retrieval-augmented generation pipeline built from scratch: chunking, embeddings, cosine-similarity retrieval, grounded context building, citation validation, and recall@k evaluation. Answers come from a real LLM (Groq) when a key is set, or a simpler extractive fallback otherwise.

Upload prep notes (PDF, DOCX, or plain text) and ask questions. Answers are grounded in the actual uploaded text and cite the source chunk, or the system says it doesn't know rather than guessing.

## Running it

pip install -r requirements.txt

For real LLM answers, copy .env.example to .env and add a Groq API key (free, from console.groq.com). Skip this and it still works, just with simpler answers.

uvicorn app.main:app --reload

Open http://127.0.0.1:8000/ for the UI, or /docs for the Swagger view.

## Tests

pytest tests/ -v

13 tests. See TESTING_NOTES.md for bugs found while building this.

## Endpoints

- POST /api/rag/ingest - chunk, embed, and store raw text
- POST /api/rag/upload - upload a .txt/.pdf/.docx file
- GET /api/rag/sources - list ingested sources
- POST /api/rag/query - ask a question
- POST /api/rag/evaluate - recall@k on retrieval

## Code layout

app/ folder contains:
- chunking.py - word-based chunking with overlap
- embeddings.py - masked mean pooling and L2 normalize
- retrieval.py - cosine similarity, top-k
- context.py - grounded context within a word budget
- citation.py - rejects answers citing unsupported ids
- evaluation.py - recall@k
- generation.py - LLM answer generation plus fallback
- file_parser.py - pulls text out of pdf/docx/txt uploads
- pipeline.py - wires the above into ingest/query/evaluate
- main.py - FastAPI app
- static/index.html - the web UI

Note: embeddings.py is fully built and tested against the reference cases, but the live pipeline uses TF-IDF instead. An alternative using this primitive was tried and measured to retrieve worse, so TF-IDF was kept. Details in TESTING_NOTES.md.

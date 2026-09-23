"""
AI Placement & Interview Prep Assistant — RAG API
Run with: uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/ for the web UI, or /docs for the Swagger demo.
"""
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import os

load_dotenv()

from app import pipeline
from app.file_parser import extract_text

app = FastAPI(
    title="Interview Prep Assistant — RAG API",
    description="Upload prep documents, ask questions, get cited answers grounded in your own material.",
    version="1.0.0",
)

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


class IngestRequest(BaseModel):
    text: str
    source: str
    chunk_size: int = 120
    overlap: int = 20


class QueryRequest(BaseModel):
    question: str
    k: int = 3
    max_words: int = 150


class EvaluateRequest(BaseModel):
    question: str
    expected_ids: list[str]
    k: int = 3


@app.get("/")
def root():
    """Serves the web UI. Use GET /api/status for a plain health check."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/status")
def status():
    return {"status": "ok", "service": "Interview Prep Assistant RAG API"}


@app.post("/api/rag/ingest")
def ingest(req: IngestRequest):
    """Chunk, embed, and store raw pasted text so it becomes searchable."""
    return pipeline.ingest_document(req.text, req.source, req.chunk_size, req.overlap)


@app.post("/api/rag/upload")
async def upload(file: UploadFile = File(...), chunk_size: int = Form(120), overlap: int = Form(20)):
    """Upload a .txt, .pdf, or .docx file — extracts text, chunks, embeds, and stores it."""
    content = await file.read()
    try:
        text = extract_text(file.filename, content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not text.strip():
        raise HTTPException(status_code=400, detail="No extractable text found in this file.")

    result = pipeline.ingest_document(text, file.filename, chunk_size, overlap)
    result["extracted_chars"] = len(text)
    return result


@app.get("/api/rag/sources")
def sources():
    """Lists the distinct document sources currently ingested."""
    return {"sources": pipeline.list_sources()}


@app.post("/api/rag/query")
def ask(req: QueryRequest):
    """Ask a question. Returns a grounded answer with citations, or an honest 'I don't know'."""
    return pipeline.query(req.question, req.k, req.max_words)


@app.post("/api/rag/evaluate")
def evaluate(req: EvaluateRequest):
    """Measure retrieval quality (recall@k) against known expected evidence ids."""
    return pipeline.evaluate(req.question, req.expected_ids, req.k)

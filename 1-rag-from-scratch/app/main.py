from fastapi import APIRouter, Depends, FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import os

load_dotenv()

from app import pipeline, settings
from app.auth import require_api_key
from app.file_parser import extract_text

app = FastAPI(
    title="Interview Prep Assistant — RAG API",
    description="Upload prep documents, ask questions, get cited answers grounded in your own material.",
    version="1.0.0",
)
api = APIRouter(prefix="/api/rag", dependencies=[Depends(require_api_key)])

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


class IngestRequest(BaseModel):
    text: str = Field(min_length=1, max_length=settings.MAX_TEXT_CHARS)
    source: str = Field(min_length=1, max_length=200)
    chunk_size: int = Field(120, ge=1, le=1000)
    overlap: int = Field(20, ge=0)


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    k: int = Field(3, ge=1, le=20)
    max_words: int = Field(150, ge=1, le=2000)


class EvaluateRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    expected_ids: list[str] = Field(min_length=1)
    k: int = Field(3, ge=1, le=20)


@app.get("/")
def root():
    """Serves the web UI. Use GET /api/status for a plain health check."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/status")
def status():
    return {"status": "ok", "service": "Interview Prep Assistant RAG API"}


def _ingest(text: str, source: str, chunk_size: int, overlap: int) -> dict:
    try:
        return pipeline.ingest_document(text, source, chunk_size, overlap)
    except pipeline.IngestError as e:
        raise HTTPException(status_code=400, detail=str(e))


@api.post("/ingest")
def ingest(req: IngestRequest):
    """Chunk, embed, and store raw pasted text so it becomes searchable."""
    return _ingest(req.text, req.source, req.chunk_size, req.overlap)


@api.post("/upload")
async def upload(
    file: UploadFile = File(...),
    chunk_size: int = Form(120, ge=1, le=1000),
    overlap: int = Form(20, ge=0),
):
    """Upload a .txt, .pdf, or .docx file — extracts text, chunks, embeds, and stores it."""
    content = bytearray()
    while piece := await file.read(settings.UPLOAD_READ_CHUNK_BYTES):
        content.extend(piece)
        if len(content) > settings.MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"File is larger than the {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB upload limit.",
            )

    try:
        text = extract_text(file.filename, bytes(content))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not text.strip():
        raise HTTPException(status_code=400, detail="No extractable text found in this file.")

    result = _ingest(text, file.filename, chunk_size, overlap)
    result["extracted_chars"] = len(text)
    return result


@api.get("/sources")
def sources():
    """Lists the distinct document sources currently ingested."""
    return {"sources": pipeline.list_sources()}


@api.post("/query")
def ask(req: QueryRequest):
    """Ask a question. Returns a grounded answer with citations, or an honest 'I don't know'."""
    return pipeline.query(req.question, req.k, req.max_words)


@api.post("/evaluate")
def evaluate(req: EvaluateRequest):
    """Measure retrieval quality (recall@k) against known expected evidence ids."""
    try:
        return pipeline.evaluate(req.question, req.expected_ids, req.k)
    except pipeline.NothingIngestedError as e:
        raise HTTPException(status_code=409, detail=str(e))


app.include_router(api)

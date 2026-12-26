"""One FastAPI application: RAG, the ReAct agent and the MCP server.

    uvicorn app.main:app --reload
"""
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse

load_dotenv()

from app.agent.router import router as agent_router
from app.mcp_server.router import router as mcp_router
from app.rag.router import router as rag_router
from app.rag.sample_notes import env_flag, load_sample_notes

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if env_flag("LOAD_SAMPLE_NOTES", False):
        load_sample_notes()
    yield


app = FastAPI(
    title="Interview Prep Assistant",
    description=(
        "Retrieval-augmented answers (/api/rag), a tool-using agent with an approval step (/api/agent), "
        "and an MCP server (/mcp). The agent searches the same notes through the MCP server's search_notes tool."
    ),
    version="2.0.0",
    lifespan=lifespan,
)
app.include_router(rag_router)
app.include_router(agent_router)
app.include_router(mcp_router)

_PAGES = {"rag": "rag.html", "agent": "agent.html", "mcp": "mcp.html"}


@app.get("/", response_class=HTMLResponse)
def home():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/ui/{page}")
def ui(page: str):
    """The three small web consoles: /ui/rag, /ui/agent and /ui/mcp."""
    name = _PAGES.get(page)
    if name is None:
        return HTMLResponse("Unknown page. Use /ui/rag, /ui/agent or /ui/mcp.", status_code=404)
    return FileResponse(os.path.join(STATIC_DIR, name))


@app.get("/api/status")
def status():
    return {"status": "ok", "service": "Interview Prep Assistant"}

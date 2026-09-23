"""
AI Placement & Interview Prep Assistant — MCP Server API
Run with: uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/ for the web UI (an MCP client console),
or /docs for the Swagger demo.
"""
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Any
import os

from app.server import handle_request

app = FastAPI(
    title="Interview Prep Assistant — MCP Server",
    description="Exposes search_notes and get_company_info tools, plus a prep-notes resource, over JSON-RPC 2.0 (MCP).",
    version="1.0.0",
)

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


class JsonRpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: Any
    method: str
    params: dict = {}


@app.get("/")
def root():
    """Serves the MCP client console UI. Use GET /api/status for a plain health check."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/status")
def status():
    return {"status": "ok", "service": "Interview Prep Assistant MCP Server"}


@app.post("/mcp/initialize")
def initialize(req: JsonRpcRequest):
    return handle_request(req.model_dump())


@app.post("/mcp/tools/list")
def tools_list(req: JsonRpcRequest):
    return handle_request(req.model_dump())


@app.post("/mcp/tools/call")
def tools_call(req: JsonRpcRequest):
    return handle_request(req.model_dump())


@app.post("/mcp/resources/list")
def resources_list(req: JsonRpcRequest):
    return handle_request(req.model_dump())


@app.post("/mcp/resources/read")
def resources_read(req: JsonRpcRequest):
    return handle_request(req.model_dump())

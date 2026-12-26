from fastapi import FastAPI, Response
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
    id: Any = None
    method: str
    params: dict | None = None


def _respond(req: JsonRpcRequest):
    body = req.model_dump()
    if "id" not in req.model_fields_set:
        del body["id"]  # a notification, as opposed to "id": null
    response = handle_request(body)
    return Response(status_code=202) if response is None else response


@app.get("/")
def root():
    """Serves the MCP client console UI. Use GET /api/status for a plain health check."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/status")
def status():
    return {"status": "ok", "service": "Interview Prep Assistant MCP Server"}


@app.post("/mcp/initialize")
def initialize(req: JsonRpcRequest):
    return _respond(req)


@app.post("/mcp/tools/list")
def tools_list(req: JsonRpcRequest):
    return _respond(req)


@app.post("/mcp/tools/call")
def tools_call(req: JsonRpcRequest):
    return _respond(req)


@app.post("/mcp/resources/list")
def resources_list(req: JsonRpcRequest):
    return _respond(req)


@app.post("/mcp/resources/read")
def resources_read(req: JsonRpcRequest):
    return _respond(req)

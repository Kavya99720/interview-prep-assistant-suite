import json

from app.mcp_server.tools import build_tool_descriptor
from app.rag import pipeline
from app.shared import settings
from app.mcp_server.validation import validate_arguments

# Revisions reachable through the initialize handshake (mcp_types/version.py).
SUPPORTED_PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")
LATEST_PROTOCOL_VERSION = SUPPORTED_PROTOCOL_VERSIONS[-1]
SERVER_INFO = {"name": "interview-prep-mcp", "version": "1.0.0"}

# Fictional sample data: none of these companies exist.
COMPANY_INFO = {
    "example robotics": "Fictional company. Its software internship has three interview rounds: "
                        "an online coding test, a technical interview and a behavioral interview.",
    "sample analytics": "Fictional company. Its data analyst process has two interview rounds: "
                        "an SQL exercise and a case discussion.",
}

NOTES_RESOURCE_URI = "prep://notes/all"
NO_NOTES = "No notes are loaded. Upload documents through /api/rag/upload, or set LOAD_SAMPLE_NOTES=true."


def search_notes(query: str) -> dict:
    """Best-matching passages from the loaded notes (the RAG pipeline's index)."""
    if pipeline.chunk_count() == 0:
        return {"matches": [], "note": NO_NOTES}
    chunks = pipeline.search(query, settings.NOTES_SEARCH_K)
    return {
        "matches": [
            {"id": c["id"], "source": c["source"], "score": round(c["score"], 4), "text": c["text"]}
            for c in chunks
        ]
    }


def get_company_info(company: str) -> dict:
    info = COMPANY_INFO.get(company.lower().strip())
    return {"info": info or "No information available for this company."}


TOOL_HANDLERS = {
    "search_notes": search_notes,
    "get_company_info": get_company_info,
}

TOOLS = [
    build_tool_descriptor(
        "search_notes",
        "Search the loaded interview prep notes and return the best-matching passages with scores.",
        {"query": {"type": "string"}},
        ["query"],
    ),
    build_tool_descriptor(
        "get_company_info",
        "Get sample interview-process notes about a company (entries are fictional).",
        {"company": {"type": "string"}},
        ["company"],
    ),
]

RESOURCES = [
    {
        "uri": NOTES_RESOURCE_URI,
        "name": "interview-prep-notes",
        "title": "All loaded interview prep notes",
        "description": "The text of every note currently loaded into the search index.",
        "mimeType": "text/plain",
    }
]


def read_resource(uri: str) -> dict:
    if uri != NOTES_RESOURCE_URI:
        raise KeyError(uri)
    texts = pipeline.all_chunk_texts()
    text = "\n".join(texts)[: settings.MAX_TEXT_CHARS] if texts else NO_NOTES
    return {"contents": [{"uri": uri, "mimeType": "text/plain", "text": text}]}


def call_tool(name: str, arguments: dict) -> dict:
    descriptor = next((t for t in TOOLS if t["name"] == name), None)
    handler = TOOL_HANDLERS.get(name)

    if descriptor is None or handler is None:
        raise LookupError(f"Unknown tool: {name}")

    validation = validate_arguments(arguments, descriptor["inputSchema"])
    if not validation["valid"]:
        return {
            "content": [{"type": "text", "text": json.dumps(validation)}],
            "isError": True,
        }

    result = handler(**arguments)
    return {
        "content": [{"type": "text", "text": json.dumps(result)}],
        "structuredContent": result,
        "isError": False,
    }


def success(request_id, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def failure(request_id, code: int, message: str, data=None) -> dict:
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


def handle_request(request: dict) -> dict | None:
    """Handles one JSON-RPC message. Returns None for notifications."""
    request_id = request.get("id")
    if request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
        return failure(request_id, -32600, "Invalid Request")

    # A message without an id is a notification (for example
    # notifications/initialized) and must not be answered.
    if "id" not in request:
        return None

    method = request["method"]
    params = request.get("params")
    if params is None:
        params = {}
    if not isinstance(params, dict):
        return failure(request_id, -32602, "params must be an object")

    if method == "initialize":
        requested = params.get("protocolVersion")
        return success(request_id, {
            "protocolVersion": requested if requested in SUPPORTED_PROTOCOL_VERSIONS else LATEST_PROTOCOL_VERSION,
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": SERVER_INFO,
        })

    if method == "ping":
        return success(request_id, {})

    if method == "tools/list":
        return success(request_id, {"tools": TOOLS})

    if method == "tools/call":
        arguments = params.get("arguments")
        if arguments is None:
            arguments = {}
        if not isinstance(arguments, dict):
            return failure(request_id, -32602, "arguments must be an object")
        try:
            result = call_tool(params.get("name"), arguments)
            return success(request_id, result)
        except LookupError as e:
            return failure(request_id, -32602, str(e))

    if method == "resources/list":
        return success(request_id, {"resources": RESOURCES})

    if method == "resources/read":
        try:
            result = read_resource(params.get("uri"))
            return success(request_id, result)
        except KeyError:
            return failure(request_id, -32002, f"Unknown resource: {params.get('uri')}")

    return failure(request_id, -32601, "Method not found")

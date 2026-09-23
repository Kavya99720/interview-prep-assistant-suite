"""
MCP server core for the Interview Prep Assistant.
Exposes tools (search_notes, get_company_info) and a resource
(interview prep policies/notes) over JSON-RPC 2.0, following the same
primitives verified in app/protocol.py, tools.py, validation.py,
dispatch.py, resources.py.
"""
import json

from app.protocol import build_request
from app.tools import build_tool_descriptor
from app.validation import validate_arguments

PROTOCOL_VERSION = "2026-07-28"
SERVER_INFO = {"name": "interview-prep-mcp", "version": "1.0.0"}

# --- Application data ---------------------------------------------------

PREP_NOTES = {
    "dsa": "Binary search runs in O(log n). Hash maps give O(1) average lookup. "
           "Review sorting algorithms and their time complexities before interviews.",
    "behavioral": "Use the STAR method: Situation, Task, Action, Result. "
                  "Prepare 3-4 stories covering conflict, leadership, and failure.",
    "resume": "Keep resume to one page as a fresher. Use action verbs and quantify impact "
              "wherever possible (e.g. 'reduced processing time by 40%').",
}

COMPANY_INFO = {
    "intellipaat": "Edtech company; historically used as a lead-generation/sales funnel "
                   "disguised as interviews — approach with caution.",
    "walmart": "Software Engineering Intern roles typically involve a 4-round interview process.",
}

RESOURCE_DATA = {
    "prep://notes/all": {
        "name": "interview-prep-notes",
        "title": "All interview prep notes",
        "description": "Combined DSA, behavioral, and resume prep notes.",
        "mimeType": "text/plain",
        "text": "\n".join(PREP_NOTES.values()),
    }
}


def search_notes(query: str) -> dict:
    terms = set(query.lower().split())
    matches = [
        {"topic": topic, "text": text}
        for topic, text in PREP_NOTES.items()
        if topic in terms or terms.intersection(text.lower().split())
    ]
    return {"matches": matches}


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
        "Search interview prep notes (DSA, behavioral, resume) by keyword.",
        {"query": {"type": "string"}},
        ["query"],
    ),
    build_tool_descriptor(
        "get_company_info",
        "Get known information/warnings about a target company.",
        {"company": {"type": "string"}},
        ["company"],
    ),
]

RESOURCES = [
    {"uri": uri, "name": d["name"], "title": d["title"], "description": d["description"], "mimeType": d["mimeType"]}
    for uri, d in RESOURCE_DATA.items()
]


def read_resource(uri: str) -> dict:
    if uri not in RESOURCE_DATA:
        raise KeyError(uri)
    data = RESOURCE_DATA[uri]
    return {"contents": [{"uri": uri, "mimeType": data["mimeType"], "text": data["text"]}]}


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


# --- JSON-RPC envelope ---------------------------------------------------

def success(request_id, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def failure(request_id, code: int, message: str, data=None) -> dict:
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


def handle_request(request: dict) -> dict:
    request_id = request.get("id")
    if request.get("jsonrpc") != "2.0" or "method" not in request:
        return failure(request_id, -32600, "Invalid Request")

    method = request["method"]
    params = request.get("params", {})

    if method == "initialize" or method == "server/discover":
        return success(request_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": True, "resources": True},
            "serverInfo": SERVER_INFO,
        })

    if method == "tools/list":
        return success(request_id, {"tools": TOOLS})

    if method == "tools/call":
        try:
            result = call_tool(params.get("name"), params.get("arguments", {}))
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

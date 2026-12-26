import json

from app.tools import build_tool_descriptor
from app.validation import validate_arguments

# Revisions reachable through the initialize handshake (mcp_types/version.py).
SUPPORTED_PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")
LATEST_PROTOCOL_VERSION = SUPPORTED_PROTOCOL_VERSIONS[-1]
SERVER_INFO = {"name": "interview-prep-mcp", "version": "1.0.0"}

PREP_NOTES = {
    "dsa": "Binary search runs in O(log n). Hash maps give O(1) average lookup. "
           "Review sorting algorithms and their time complexities before interviews.",
    "behavioral": "Use the STAR method: Situation, Task, Action, Result. "
                  "Prepare 3-4 stories covering conflict, leadership, and failure.",
    "resume": "Keep resume to one page as a fresher. Use action verbs and quantify impact "
              "wherever possible (e.g. 'reduced processing time by 40%').",
}

# Fictional sample data: none of these companies exist.
COMPANY_INFO = {
    "example robotics": "Fictional company. Its software internship has three interview rounds: "
                        "an online coding test, a technical interview and a behavioral interview.",
    "sample analytics": "Fictional company. Its data analyst process has two interview rounds: "
                        "an SQL exercise and a case discussion.",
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
        "Get sample interview-process notes about a company (entries are fictional).",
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

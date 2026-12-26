"""The agent's notes tool: it asks the MCP server's search_notes tool.

The call is a JSON-RPC tools/call message handed to the MCP server's request
handler inside the same process. It exercises the MCP message format and the
tool's argument validation, but it is not a network client; the real-client
test in tests/mcp_server covers the transport.
"""
from app.mcp_server.server import handle_request


def search_notes(action_input: str) -> str:
    response = handle_request({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "search_notes", "arguments": {"query": action_input}},
    })
    if response is None or "error" in response:
        return "search_notes failed: the MCP server returned an error."
    result = response["result"]
    if result.get("isError"):
        return "search_notes rejected its input."
    data = result["structuredContent"]
    if not data["matches"]:
        return data.get("note") or "No matching notes found."
    return " ".join(f"[{m['id']}] {m['text']}" for m in data["matches"])

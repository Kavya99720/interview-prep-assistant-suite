"""
Step: Build an MCP Request
Constructs the JSON-RPC 2.0 request envelope used for every MCP
operation (discovery, tool calls, resource reads).
"""


def build_request(request_id, method: str, params: dict = None) -> dict:
    """
    Returns: {"jsonrpc": "2.0", "id": request_id, "method": method[, "params": params]}
    """
    request = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": method,
    }
    if params is not None:
        request["params"] = params
    return request

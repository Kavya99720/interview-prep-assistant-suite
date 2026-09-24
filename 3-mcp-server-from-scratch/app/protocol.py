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

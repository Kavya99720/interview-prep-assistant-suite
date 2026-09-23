"""
Step: Dispatch an MCP Tool Call
Routes a validated tool call to its registered function and wraps the
result in the MCP text-content shape. Unknown tools return isError=true.
"""


def dispatch_tool_call(name: str, arguments: dict, documents: dict, orders: dict) -> dict:
    """
    Returns: {"isError": bool, "content": [{"type": "text", "text": str}]}
    """
    if name == "search_docs":
        query = arguments["query"].lower()
        matches = [text for topic, text in documents.items() if topic in query or query in topic]
        text = " ".join(matches) if matches else "No matching document found."
        return {"isError": False, "content": [{"type": "text", "text": text}]}

    if name == "get_order_status":
        order_id = arguments["order_id"]
        text = orders.get(order_id, "Order not found.")
        return {"isError": False, "content": [{"type": "text", "text": text}]}

    return {"isError": True, "content": [{"type": "text", "text": f"Unknown tool: {name}"}]}

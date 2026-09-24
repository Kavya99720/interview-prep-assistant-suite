def build_tool_descriptor(name: str, description: str, properties: dict, required: list) -> dict:
    """
    Returns: {"name": ..., "description": ..., "inputSchema": {...}}
    """
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        },
    }

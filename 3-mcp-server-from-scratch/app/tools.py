"""
Step: Build an MCP Tool Descriptor
Combines tool identity with a JSON Schema input contract so a client
can discover and correctly call a tool without seeing its implementation.
"""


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

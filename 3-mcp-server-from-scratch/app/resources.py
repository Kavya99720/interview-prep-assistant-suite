"""
Step: Read an MCP Resource
Resolves a resource URI against a registry, returning its contents
with MIME type, or an empty result if the URI is unknown.
"""


def read_resource(uri: str, resources: dict) -> dict:
    """
    Returns: {"found": bool, "contents": [{"uri", "mimeType", "text"}] or []}
    """
    resource = resources.get(uri)
    if resource is None:
        return {"found": False, "contents": []}

    return {
        "found": True,
        "contents": [
            {
                "uri": uri,
                "mimeType": resource["mimeType"],
                "text": resource["text"],
            }
        ],
    }

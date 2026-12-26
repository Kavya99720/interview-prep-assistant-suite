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

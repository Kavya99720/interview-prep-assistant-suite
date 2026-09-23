"""
Step: Authorize a Tool Call
Permission gate between parsing and dispatch: confirms the tool is
registered, required arguments are present, and approval has been
granted for actions marked as approval-required.
"""


def authorize_tool_call(tool_name: str, arguments: dict, policies: dict, approved: bool) -> dict:
    """
    Returns: {"allowed": bool, "reason": str, "missing": list[str]}
    """
    policy = policies.get(tool_name)

    if policy is None:
        return {"allowed": False, "reason": "unknown_tool", "missing": []}

    required_fields = policy.get("required_fields", [])
    missing = [field for field in required_fields if field not in arguments]
    if missing:
        return {"allowed": False, "reason": "missing_arguments", "missing": missing}

    if policy.get("requires_approval") and not approved:
        return {"allowed": False, "reason": "approval_required", "missing": []}

    return {"allowed": True, "reason": "allowed", "missing": []}

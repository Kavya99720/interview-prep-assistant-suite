"""
Step: Validate Tool Arguments
Checks a tool call's arguments against its declared inputSchema:
missing required fields, undeclared fields, and type mismatches.
"""

_TYPE_CHECKS = {
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
}


def validate_arguments(arguments: dict, input_schema: dict) -> dict:
    """
    Returns: {"valid": bool, "missing": list, "unknown": list, "invalid_types": list}
    """
    properties = input_schema.get("properties", {})
    required = input_schema.get("required", [])

    missing = [field for field in required if field not in arguments]
    unknown = [field for field in arguments if field not in properties]

    invalid_types = []
    for field, value in arguments.items():
        if field in properties:
            expected_type = properties[field].get("type")
            check = _TYPE_CHECKS.get(expected_type)
            if check and not check(value):
                invalid_types.append(field)

    valid = not missing and not unknown and not invalid_types

    return {
        "valid": valid,
        "missing": missing,
        "unknown": unknown,
        "invalid_types": invalid_types,
    }

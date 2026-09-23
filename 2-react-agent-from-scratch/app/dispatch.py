"""
Step: Dispatch a Tool Call
Resolves a requested tool name against a registry and calls it with
the raw input, returning exactly what the tool produces.
"""
import ast
import operator

# --- Tools ------------------------------------------------------------

_FACTS = {
    "berlin population": "3,755,000",
}

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def _safe_eval(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Unsupported expression")


def calculator(action_input: str) -> str:
    tree = ast.parse(action_input, mode="eval")
    result = _safe_eval(tree.body)
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return str(result)


def lookup(action_input: str) -> str:
    key = action_input.strip().lower()
    if key in _FACTS:
        return f"{key}: {_FACTS[key]}"
    return f"No data for: {key}"


TOOL_REGISTRY = {
    "calculator": calculator,
    "lookup": lookup,
}


# --- Dispatcher ---------------------------------------------------------

def dispatch(action: str, action_input: str, tools: dict = None) -> str:
    """
    Returns: exactly what the resolved tool produces, or
    "Unknown tool: {action}" if the name isn't registered.

    tools: registry to dispatch against (defaults to TOOL_REGISTRY,
    but accepting it as a parameter keeps this testable/injectable).
    """
    registry = tools if tools is not None else TOOL_REGISTRY
    if action not in registry:
        return f"Unknown tool: {action}"
    return registry[action](action_input)

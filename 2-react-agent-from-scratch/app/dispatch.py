import ast
import operator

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
    try:
        tree = ast.parse(action_input, mode="eval")
        result = _safe_eval(tree.body)
        if isinstance(result, float) and result.is_integer():
            result = int(result)
        return str(result)
    except Exception:
        return f"Invalid expression: {action_input}"


def lookup(action_input: str) -> str:
    key = action_input.strip().lower()
    if key in _FACTS:
        return f"{key}: {_FACTS[key]}"
    return f"No data for: {key}"


TOOL_REGISTRY = {
    "calculator": calculator,
    "lookup": lookup,
}


def dispatch(action: str, action_input: str, tools: dict = None) -> str:
    registry = tools if tools is not None else TOOL_REGISTRY
    if action not in registry:
        return f"Unknown tool: {action}"
    return registry[action](action_input)

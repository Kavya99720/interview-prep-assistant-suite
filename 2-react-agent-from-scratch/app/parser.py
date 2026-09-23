"""
Step: Parse a ReAct Step
Turns raw model text into a predictable structure: either an action
(tool_name + tool_input) or a finish (final_answer).
"""
import re


def parse_step(text: str) -> dict:
    """
    Returns: {"thought": str|None, "action": str|None,
              "action_input": str|None, "final_answer": str|None}
    """
    result = {
        "thought": None,
        "action": None,
        "action_input": None,
        "final_answer": None,
    }

    patterns = {
        "thought": r"^Thought:\s*(.*)$",
        "action": r"^Action:\s*(.*)$",
        "action_input": r"^Action Input:\s*(.*)$",
        "final_answer": r"^Final Answer:\s*(.*)$",
    }

    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.MULTILINE)
        if match:
            result[key] = match.group(1).strip()

    return result

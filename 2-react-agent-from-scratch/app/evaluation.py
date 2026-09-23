"""
Step: Evaluate an Agent Trajectory
Compares the actual tool-call sequence against an expected path,
either requiring an exact match (strict) or an in-order subsequence
match (ordered_subset), plus a separate step-budget check.
"""


def _calls_equal(a: dict, b: dict) -> bool:
    return a["action"] == b["action"] and a["action_input"] == b["action_input"]


def evaluate_trajectory(actual_calls: list, expected_calls: list, mode: str, max_steps: int) -> dict:
    """
    Returns: {"passed": bool, "matched_steps": int, "required_steps": int,
              "extra_steps": int, "within_budget": bool}
    """
    required_steps = len(expected_calls)
    within_budget = len(actual_calls) <= max_steps
    extra_steps = max(len(actual_calls) - required_steps, 0)

    if mode == "strict":
        matched_steps = sum(
            1
            for a, e in zip(actual_calls, expected_calls)
            if _calls_equal(a, e)
        )
        path_ok = (
            len(actual_calls) == len(expected_calls)
            and matched_steps == required_steps
        )
    else:  # ordered_subset
        matched_steps = 0
        for call in actual_calls:
            if matched_steps < len(expected_calls) and _calls_equal(call, expected_calls[matched_steps]):
                matched_steps += 1
        path_ok = matched_steps == required_steps

    return {
        "passed": path_ok and within_budget,
        "matched_steps": matched_steps,
        "required_steps": required_steps,
        "extra_steps": extra_steps,
        "within_budget": within_budget,
    }

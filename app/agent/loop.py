def run_react_loop(steps: list, max_steps: int, tools: dict) -> dict:
    """
    Returns: {"status": "completed"|"max_steps"|"invalid_step",
              "answer": str|None, "trajectory": list}
    """
    trajectory = []

    for decision in steps[:max_steps]:
        if decision.get("final_answer") is not None:
            return {
                "status": "completed",
                "answer": decision["final_answer"],
                "trajectory": trajectory,
            }

        action = decision.get("action")
        action_input = decision.get("action_input")

        if action is None or action_input is None:
            return {"status": "invalid_step", "answer": None, "trajectory": trajectory}

        if action in tools:
            observation = tools[action](action_input)
        else:
            observation = f"Unknown tool: {action}"

        trajectory.append(
            {"action": action, "action_input": action_input, "observation": observation}
        )

    return {"status": "max_steps", "answer": None, "trajectory": trajectory}

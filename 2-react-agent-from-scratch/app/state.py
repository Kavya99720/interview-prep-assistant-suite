"""
Step: Advance the Agent State
Records each action+observation into both the scratchpad (for the next
model turn) and the trajectory (structured, for engineers/evaluation).
A final step marks the run completed instead.
"""


def advance_state(state: dict, step: dict, observation) -> dict:
    """
    Returns: a new state dict (input state is never mutated).
    """
    new_state = dict(state)

    if step.get("final_answer") is not None:
        new_state["status"] = "completed"
        new_state["final_answer"] = step["final_answer"]
        new_state["scratchpad"] = (
            state["scratchpad"]
            + f"Thought: {step['thought']}\nFinal Answer: {step['final_answer']}"
        )
        # trajectory untouched on a final step
        new_state["trajectory"] = state["trajectory"]
        return new_state

    entry = {
        "action": step["action"],
        "action_input": step["action_input"],
        "observation": observation,
    }
    new_state["trajectory"] = state["trajectory"] + [entry]
    new_state["scratchpad"] = (
        state["scratchpad"]
        + f"Thought: {step['thought']}\n"
        + f"Action: {step['action']}\n"
        + f"Action Input: {step['action_input']}\n"
        + f"Observation: {observation}\n"
    )
    new_state["status"] = state["status"]
    new_state["final_answer"] = state["final_answer"]
    return new_state

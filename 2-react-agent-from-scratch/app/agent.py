"""
ReAct agent runtime for the Interview Prep Assistant.

Wires together all 6 verified primitives into a live agent:
- generation.generate_step() decides the next Thought/Action (LLM-driven,
  with a rule-based fallback when no API key is set)
- parser.parse_step() turns that text into a structured decision
- policies.POLICIES + authorize_tool_call() gate execution before dispatch
- dispatch.TOOL_REGISTRY-style tools actually execute
- state.advance_state() records the scratchpad + trajectory
- The loop below mirrors run_react_loop's contract, but calls a live
  decision-maker each turn instead of replaying a fixed steps list
  (the same pattern TensorTonic's own capstone used for run_support_agent).
"""
from app.parser import parse_step
from app.dispatch import calculator, lookup
from app.state import advance_state
from app.authorize import authorize_tool_call
from app.policies import POLICIES
from app.generation import generate_step


def calculate_cgpa(action_input: str) -> str:
    try:
        pairs = [p.split(",") for p in action_input.split(";") if p.strip()]
        total_points = sum(float(gp) * float(cr) for gp, cr in pairs)
        total_credits = sum(float(cr) for _, cr in pairs)
        cgpa = total_points / total_credits if total_credits else 0
        return f"{round(cgpa, 2)}"
    except Exception:
        return "Invalid input format. Use 'grade_point,credits;grade_point,credits'"


def check_eligibility(action_input: str) -> str:
    try:
        cgpa_str, min_str = action_input.split(",")
        cgpa, minimum = float(cgpa_str), float(min_str)
        return "eligible" if cgpa >= minimum else "not_eligible"
    except Exception:
        return "Invalid input format. Use 'cgpa,min_required'"


def check_resume_length(action_input: str) -> str:
    word_count = len(action_input.split())
    if word_count == 0:
        return "No text provided."
    limit = 600
    status = "within one-page guideline" if word_count <= limit else "likely exceeds one page — consider trimming"
    return f"{word_count} words — {status}"


def complexity_lookup(action_input: str) -> str:
    COMPLEXITIES = {
        "binary search": "O(log n)",
        "linear search": "O(n)",
        "bubble sort": "O(n^2)",
        "merge sort": "O(n log n)",
        "quick sort": "O(n log n) average, O(n^2) worst case",
        "hash map lookup": "O(1) average",
        "hash map": "O(1) average",
        "hash search": "O(1) average",
        "hash table search": "O(1) average",
        "hashtable": "O(1) average",
        "array access": "O(1)",
        "binary tree search": "O(log n) balanced, O(n) worst case",
    }
    key = action_input.strip().lower()
    return COMPLEXITIES.get(key, f"No complexity data for: {key}")


TOOLS = {
    "calculator": calculator,
    "lookup": lookup,
    "calculate_cgpa": calculate_cgpa,
    "check_eligibility": check_eligibility,
    "check_resume_length": check_resume_length,
    "complexity_lookup": complexity_lookup,
}


def run_agent(question: str, max_steps: int = 5, approved_tools: list[str] = None) -> dict:
    approved_tools = approved_tools or []
    state = {"status": "running", "scratchpad": f"Question: {question}", "trajectory": [], "final_answer": None}

    for _ in range(max_steps):
        model_reply = generate_step(state["scratchpad"])
        decision = parse_step(model_reply)

        if decision["final_answer"] is not None:
            state = advance_state(state, decision, None)
            return {"status": "completed", "answer": state["final_answer"], "trajectory": state["trajectory"]}

        action = decision["action"]
        action_input = decision["action_input"]

        if action is None:
            return {"status": "completed", "answer": model_reply.strip(), "trajectory": state["trajectory"]}

        auth = authorize_tool_call(
            action,
            {"action_input": action_input},
            POLICIES,
            approved=(action in approved_tools),
        )

        if not auth["allowed"] and auth["reason"] == "approval_required":
            return {
                "status": "awaiting_approval",
                "pending_tool": action,
                "pending_input": action_input,
                "message": f"'{action}' requires approval before it can run. Re-submit with approved_tools=['{action}'] to proceed.",
                "trajectory": state["trajectory"],
            }

        if not auth["allowed"]:
            observation = f"Blocked: {auth['reason']}"
        else:
            tool = TOOLS.get(action)
            observation = tool(action_input) if tool else f"Unknown tool: {action}"

        state = advance_state(state, decision, observation)

    return {"status": "max_steps", "answer": None, "trajectory": state["trajectory"]}

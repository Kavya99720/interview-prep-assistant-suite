from app.agent.parser import parse_step
from app.agent.dispatch import calculator, lookup
from app.agent.state import advance_state
from app.agent.authorize import authorize_tool_call
from app.agent.policies import POLICIES
from app.agent.generation import FALLBACK_MODE, LLM_MODE, generate_step
from app.agent import approvals
from app.agent.complexities import COMPLEXITIES
from app.agent.notes_tool import search_notes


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
        if minimum <= 0:
            return "Invalid input: minimum required CGPA must be greater than 0."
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
    key = action_input.strip().lower()
    return COMPLEXITIES.get(key, f"No complexity data for: {key}")


TOOLS = {
    "calculator": calculator,
    "lookup": lookup,
    "calculate_cgpa": calculate_cgpa,
    "check_eligibility": check_eligibility,
    "check_resume_length": check_resume_length,
    "complexity_lookup": complexity_lookup,
    "search_notes": search_notes,
}


def run_agent(question: str, max_steps: int = 5, approval_id: str | None = None) -> dict:
    """
    Runs the loop until a final answer, the step limit, or a gated tool.

    With approval_id, resumes the paused run and executes exactly the stored
    tool and input; the step limit of the original run applies.
    Raises approvals.ApprovalError if the id cannot be used for this question.
    """
    if approval_id is None:
        state = {"status": "running", "scratchpad": f"Question: {question}", "trajectory": [], "final_answer": None}
        approved: set = set()
        used_fallback = False
    else:
        record = approvals.redeem(approval_id, question)
        state, max_steps, used_fallback = record["state"], record["max_steps"], record["used_fallback"]
        decision = record["decision"]
        call = (decision["action"], decision["action_input"])
        approved = record["approved"] | {call}
        state = advance_state(state, decision, TOOLS[call[0]](call[1]))

    def finish(status: str, answer, **extra) -> dict:
        return {
            "status": status,
            "answer": answer,
            "trajectory": state["trajectory"],
            "mode": FALLBACK_MODE if used_fallback else LLM_MODE,
            **extra,
        }

    while len(state["trajectory"]) < max_steps:
        model_reply, mode = generate_step(state["scratchpad"])
        used_fallback = used_fallback or mode == FALLBACK_MODE
        decision = parse_step(model_reply)

        if decision["final_answer"] is not None:
            state = advance_state(state, decision, None)
            return finish("completed", state["final_answer"])

        action = decision["action"]
        action_input = decision["action_input"]

        if action is None:
            return finish("completed", model_reply.strip())

        auth = authorize_tool_call(
            action,
            {"action_input": action_input},
            POLICIES,
            approved=(action, action_input) in approved,
        )

        if not auth["allowed"] and auth["reason"] == "approval_required":
            new_id = approvals.create(
                question,
                decision,
                state=state,
                max_steps=max_steps,
                used_fallback=used_fallback,
                approved=approved,
            )
            return finish(
                "awaiting_approval",
                None,
                approval_id=new_id,
                pending_tool=action,
                pending_input=action_input,
                expires_in_seconds=approvals.TTL_SECONDS,
                message=f"'{action}' with input '{action_input}' requires approval. "
                        "Re-submit the same question with this approval_id.",
            )

        if not auth["allowed"]:
            observation = f"Blocked: {auth['reason']}"
        else:
            tool = TOOLS.get(action)
            observation = tool(action_input) if tool else f"Unknown tool: {action}"

        state = advance_state(state, decision, observation)

    return finish("max_steps", None)

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.agent.runner import run_agent
from app.agent.approvals import ApprovalError
from app.shared.auth import require_api_key
from app.shared.settings import MAX_STEPS_LIMIT
from app.agent.evaluation import evaluate_trajectory

router = APIRouter(prefix="/api/agent", dependencies=[Depends(require_api_key)])


class RunRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    max_steps: int = Field(5, ge=1, le=MAX_STEPS_LIMIT)
    approval_id: str | None = Field(None, max_length=100)


class ToolCall(BaseModel):
    action: str
    action_input: str


class EvaluateRequest(BaseModel):
    actual_calls: list[ToolCall]
    expected_calls: list[ToolCall]
    mode: str = "ordered_subset"
    max_steps: int = Field(5, ge=1, le=MAX_STEPS_LIMIT)


@router.post("/run")
def run(req: RunRequest):
    """
    Runs the Thought->Action->Observation loop and returns the answer and trace.
    A gated tool (check_eligibility) is not executed: the response has status
    "awaiting_approval" and an approval_id. Re-submit the same question with
    that approval_id to run exactly the proposed call.
    """
    try:
        return run_agent(req.question, req.max_steps, req.approval_id)
    except ApprovalError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.post("/evaluate")
def evaluate(req: EvaluateRequest):
    """
    Grades a completed run's tool-call trajectory against an expected
    path (strict = exact match, ordered_subset = expected calls must
    appear in order, extra calls allowed) and a step budget.
    """
    actual = [c.model_dump() for c in req.actual_calls]
    expected = [c.model_dump() for c in req.expected_calls]
    return evaluate_trajectory(actual, expected, req.mode, req.max_steps)

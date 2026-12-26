from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import os

load_dotenv()

from app.agent import run_agent
from app.approvals import ApprovalError
from app.auth import require_api_key
from app.evaluation import evaluate_trajectory

app = FastAPI(
    title="Interview Prep Assistant — ReAct Agent API",
    description="A tool-using agent that thinks, calls tools (CGPA calc, eligibility check, calculator, resume checker, complexity lookup) and answers, pausing for approval before gated tools.",
    version="1.0.0",
)
api = APIRouter(prefix="/api/agent", dependencies=[Depends(require_api_key)])

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

MAX_STEPS_LIMIT = 8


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


@app.get("/")
def root():
    """Serves the web UI. Use GET /api/status for a plain health check."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/status")
def status():
    return {"status": "ok", "service": "Interview Prep Assistant ReAct Agent API"}


@api.post("/run")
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


@api.post("/evaluate")
def evaluate(req: EvaluateRequest):
    """
    Grades a completed run's tool-call trajectory against an expected
    path (strict = exact match, ordered_subset = expected calls must
    appear in order, extra calls allowed) and a step budget.
    """
    actual = [c.model_dump() for c in req.actual_calls]
    expected = [c.model_dump() for c in req.expected_calls]
    return evaluate_trajectory(actual, expected, req.mode, req.max_steps)


app.include_router(api)

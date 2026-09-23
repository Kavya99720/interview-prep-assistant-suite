"""
AI Placement & Interview Prep Assistant — ReAct Agent API
Run with: uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/ for the web UI, or /docs for the Swagger demo.
"""
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import os

load_dotenv()

from app.agent import run_agent
from app.evaluation import evaluate_trajectory

app = FastAPI(
    title="Interview Prep Assistant — ReAct Agent API",
    description="A reasoning agent that thinks, uses tools (CGPA calc, eligibility check, calculator, resume checker, complexity lookup), and answers — with a real authorization gate for sensitive tools.",
    version="1.0.0",
)

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


class RunRequest(BaseModel):
    question: str
    max_steps: int = 5
    approved_tools: list[str] = []


class ToolCall(BaseModel):
    action: str
    action_input: str


class EvaluateRequest(BaseModel):
    actual_calls: list[ToolCall]
    expected_calls: list[ToolCall]
    mode: str = "ordered_subset"
    max_steps: int = 5


@app.get("/")
def root():
    """Serves the web UI. Use GET /api/status for a plain health check."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/status")
def status():
    return {"status": "ok", "service": "Interview Prep Assistant ReAct Agent API"}


@app.post("/api/agent/run")
def run(req: RunRequest):
    """
    Runs the Thought->Action->Observation loop and returns the final
    answer + full trace. If a gated tool (e.g. check_eligibility) is
    needed, returns status "awaiting_approval" instead of executing it —
    re-submit with the tool name in approved_tools to proceed.
    """
    return run_agent(req.question, req.max_steps, req.approved_tools)


@app.post("/api/agent/evaluate")
def evaluate(req: EvaluateRequest):
    """
    Grades a completed run's tool-call trajectory against an expected
    path (strict = exact match, ordered_subset = expected calls must
    appear in order, extra calls allowed) and a step budget.
    """
    actual = [c.model_dump() for c in req.actual_calls]
    expected = [c.model_dump() for c in req.expected_calls]
    return evaluate_trajectory(actual, expected, req.mode, req.max_steps)

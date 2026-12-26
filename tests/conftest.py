import pytest

from app.agent import approvals
from app.rag import pipeline


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch):
    """Tests never call a real LLM, do not depend on a local .env, and start from empty state."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("API_KEY", raising=False)
    monkeypatch.delenv("LOAD_SAMPLE_NOTES", raising=False)
    monkeypatch.setenv("ALLOW_NO_AUTH", "true")
    approvals.reset()
    pipeline.reset_store()
    yield
    approvals.reset()
    pipeline.reset_store()

import pytest

from app import approvals


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch):
    """Tests never call a real LLM and do not depend on a local .env."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("AGENT_API_KEY", raising=False)
    monkeypatch.setenv("ALLOW_NO_AUTH", "true")
    approvals.reset()
    yield
    approvals.reset()

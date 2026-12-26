import pytest


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch):
    """Tests never call a real LLM and do not depend on a local .env."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("RAG_API_KEY", raising=False)
    monkeypatch.setenv("ALLOW_NO_AUTH", "true")

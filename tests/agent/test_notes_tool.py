"""The agent's search_notes tool goes through the MCP server's request handler to the RAG index."""
from fastapi.testclient import TestClient

from app.agent.notes_tool import search_notes
from app.agent.runner import run_agent
from app.main import app

client = TestClient(app)

NOTE = "Keep the resume to one page as a fresher and quantify impact with numbers."


def _ingest():
    assert client.post("/api/rag/ingest", json={"source": "tips", "text": NOTE}).status_code == 200


def test_tool_returns_passages_with_their_chunk_ids():
    _ingest()
    out = search_notes("how long should my resume be")
    assert "one page" in out and out.startswith("[")


def test_tool_says_so_when_no_notes_are_loaded():
    assert "No notes are loaded" in search_notes("anything")


def test_tool_reports_no_match_for_an_unrelated_query():
    _ingest()
    assert search_notes("zebra volcano submarine") == "No matching notes found."


def test_agent_uses_the_tool_for_a_notes_question():
    _ingest()
    result = run_agent("What do my notes say about quantifying impact?")
    assert [c["action"] for c in result["trajectory"]] == ["search_notes"]
    assert "quantify" in result["answer"]


def test_notes_tool_needs_no_approval():
    _ingest()
    result = run_agent("What do my notes say about the resume?")
    assert result["status"] == "completed"

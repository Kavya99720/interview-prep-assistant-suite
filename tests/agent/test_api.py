"""Limits, the approval flow, LLM-failure handling and auth."""
import logging

import pytest
from fastapi.testclient import TestClient

from app.agent import approvals

from app.agent import generation
from app.agent.runner import run_agent
from app.main import app

client = TestClient(app)

QUESTION = "Am I eligible with cgpa 9.0, min required 7.0?"


def post(**body):
    return client.post("/api/agent/run", json=body)


def proposes(*inputs):
    """A fake model that proposes check_eligibility for each input, then finishes."""
    replies = [f"Thought: check\nAction: check_eligibility\nAction Input: {i}" for i in inputs]
    replies.append("Thought: done\nFinal Answer: finished")
    iterator = iter(replies)
    return lambda scratchpad: (next(iterator), "llm")


class TestLimits:
    @pytest.mark.parametrize("max_steps", [0, 9, -1])
    def test_max_steps_out_of_range(self, max_steps):
        assert post(question="1 + 1", max_steps=max_steps).status_code == 422

    def test_question_too_long(self):
        assert post(question="a" * 2001).status_code == 422


class TestApproval:
    def test_two_step_flow_over_http(self):
        pending = post(question=QUESTION).json()
        assert pending["status"] == "awaiting_approval"
        assert pending["trajectory"] == []
        done = post(question=QUESTION, approval_id=pending["approval_id"]).json()
        assert done["answer"] == "eligible"

    def test_old_approved_tools_field_approves_nothing(self):
        result = post(question=QUESTION, approved_tools=["check_eligibility"]).json()
        assert result["status"] == "awaiting_approval"

    def test_unknown_id_is_403(self):
        assert post(question=QUESTION, approval_id="made-up").status_code == 403

    def test_id_works_once(self):
        approval_id = post(question=QUESTION).json()["approval_id"]
        assert post(question=QUESTION, approval_id=approval_id).status_code == 200
        assert post(question=QUESTION, approval_id=approval_id).status_code == 403

    def test_id_is_bound_to_the_question(self):
        approval_id = post(question=QUESTION).json()["approval_id"]
        other = "Am I eligible with cgpa 5.0, min required 7.0?"
        assert post(question=other, approval_id=approval_id).status_code == 403

    def test_id_expires(self, monkeypatch):
        clock = [1000.0]
        monkeypatch.setattr(approvals, "_now", lambda: clock[0])
        approval_id = post(question=QUESTION).json()["approval_id"]
        clock[0] += approvals.TTL_SECONDS + 1
        assert post(question=QUESTION, approval_id=approval_id).status_code == 403

    def test_a_different_input_needs_a_new_approval(self, monkeypatch):
        monkeypatch.setattr("app.agent.runner.generate_step", proposes("9.0,7.0", "5.0,7.0"))
        first = run_agent(QUESTION)
        second = run_agent(QUESTION, approval_id=first["approval_id"])
        assert second["status"] == "awaiting_approval"
        assert second["pending_input"] == "5.0,7.0"
        assert second["approval_id"] != first["approval_id"]
        assert [s["action_input"] for s in second["trajectory"]] == ["9.0,7.0"]


class TestLLMHandling:
    def test_fallback_mode_without_key(self):
        assert post(question="What is 2 + 2?").json()["mode"] == "rule_based_fallback"

    def test_llm_mode(self, monkeypatch):
        monkeypatch.setenv("GROQ_API_KEY", "fake")
        monkeypatch.setattr(generation, "_generate_with_groq", lambda *args: "Final Answer: ok")
        assert post(question="hello").json()["mode"] == "llm"

    def test_llm_error_is_logged_by_type_only(self, monkeypatch, caplog):
        def boom(*args):
            raise TimeoutError("secret-detail")

        monkeypatch.setenv("GROQ_API_KEY", "fake")
        monkeypatch.setattr(generation, "_generate_with_groq", boom)
        with caplog.at_level(logging.WARNING):
            response = post(question="What is 2 + 2?")
        assert response.json()["mode"] == "rule_based_fallback"
        assert "TimeoutError" in caplog.text
        assert "secret-detail" not in caplog.text


class TestAuth:
    def test_key_required_when_auth_is_on(self, monkeypatch):
        monkeypatch.setenv("ALLOW_NO_AUTH", "false")
        monkeypatch.setenv("API_KEY", "test-key")
        body = {"question": "What is 2 + 2?"}
        assert client.post("/api/agent/run", json=body).status_code == 401
        assert client.post("/api/agent/run", json=body, headers={"X-API-Key": "test-key"}).status_code == 200

    def test_root_and_status_skip_the_key(self, monkeypatch):
        monkeypatch.setenv("ALLOW_NO_AUTH", "false")
        assert client.get("/").status_code == 200
        assert client.get("/api/status").status_code == 200

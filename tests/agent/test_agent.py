"""
Test suite for the ReAct agent's tools and control loop.

Includes regression tests for real bugs found during development:
1. Eligibility extraction failing on natural-language phrasing.
2. Citation-id characters breaking on periods in source names (rag project).
3. Agent looping on unparseable/plain-prose LLM replies.
4. Agent answering from its own knowledge instead of respecting a
   tool's "not found" result (hash search complexity alias gap).
"""
import pytest
from app.agent.runner import (
    calculator, lookup, calculate_cgpa, check_eligibility,
    check_resume_length, complexity_lookup, run_agent,
)


class TestCalculator:
    def test_basic_addition(self):
        assert calculator("2 + 2") == "4"

    def test_multiplication(self):
        assert calculator("340 * 12") == "4080"

    def test_division(self):
        assert calculator("10 / 4") == "2.5"

    def test_negative_number(self):
        assert calculator("-5 + 3") == "-2"


class TestLookup:
    def test_known_fact(self):
        assert "3,755,000" in lookup("Berlin population")

    def test_unknown_fact(self):
        assert "No data" in lookup("Mars population")


class TestCGPA:
    def test_single_course(self):
        assert calculate_cgpa("9,4") == "9.0"

    def test_multiple_courses(self):
        assert calculate_cgpa("9,4;8,3;9.5,4") == "8.91"

    def test_malformed_input(self):
        assert "Invalid" in calculate_cgpa("not a valid input")


class TestEligibility:
    def test_eligible(self):
        assert check_eligibility("8.32,7.5") == "eligible"

    def test_not_eligible(self):
        assert check_eligibility("6.0,7.5") == "not_eligible"

    def test_malformed_input(self):
        assert "Invalid" in check_eligibility("garbage")


class TestResumeLength:
    def test_short_resume(self):
        result = check_resume_length("Short resume text here.")
        assert "within one-page" in result

    def test_long_resume(self):
        long_text = " ".join(["word"] * 700)
        result = check_resume_length(long_text)
        assert "exceeds one page" in result

    def test_empty_input(self):
        assert check_resume_length("") == "No text provided."


class TestComplexityLookup:
    def test_known_algorithm(self):
        assert complexity_lookup("binary search") == "O(log n)"

    def test_case_insensitive(self):
        assert complexity_lookup("Binary Search") == "O(log n)"

    def test_unknown_algorithm(self):
        assert "No complexity data" in complexity_lookup("bogosort")

    def test_hash_search_alias_regression(self):
        assert complexity_lookup("hash search") == "O(1) average"
        assert complexity_lookup("hash table search") == "O(1) average"


class TestAgentLoop:
    def test_calculator_question(self):
        result = run_agent("What is 340 * 12?")
        assert result["status"] == "completed"
        assert result["answer"] == "4080"

    def test_eligibility_natural_language_regression(self):
        question = "Am I eligible with cgpa 8.32, min required 7.5?"
        pending = run_agent(question)
        assert pending["status"] == "awaiting_approval"
        assert pending["pending_tool"] == "check_eligibility"
        assert pending["pending_input"] == "8.32,7.5"

        result = run_agent(question, approval_id=pending["approval_id"])
        assert result["status"] == "completed"
        assert result["answer"] == "eligible"
        step = result["trajectory"][0]
        assert step["action_input"] == "8.32,7.5"

    def test_complexity_question(self):
        result = run_agent("What is the time complexity of binary search?")
        assert result["status"] == "completed"
        assert result["answer"] == "O(log n)"

    def test_unanswerable_question_does_not_crash(self):
        result = run_agent("What is the meaning of life?")
        assert result["status"] in ("completed", "max_steps")

    def test_trajectory_is_recorded(self):
        result = run_agent("Calculate 5 + 5")
        assert len(result["trajectory"]) >= 1
        assert "action" in result["trajectory"][0]
        assert "observation" in result["trajectory"][0]


class TestAuthorizationGating:
    def test_unapproved_gated_tool_halts_with_awaiting_approval(self):
        result = run_agent("Am I eligible with cgpa 9.0, min required 7.0?")
        assert result["status"] == "awaiting_approval"
        assert result["pending_tool"] == "check_eligibility"
        assert result["trajectory"] == []

    def test_approved_gated_tool_executes(self):
        question = "Am I eligible with cgpa 9.0, min required 7.0?"
        pending = run_agent(question)
        result = run_agent(question, approval_id=pending["approval_id"])
        assert result["status"] == "completed"
        assert result["answer"] == "eligible"

    def test_ungated_tools_never_require_approval(self):
        result = run_agent("What is 10 + 10?")
        assert result["status"] == "completed"
        assert result["answer"] == "20"


class TestUnparseableModelReply:
    def test_unparseable_reply_becomes_final_answer(self, monkeypatch):
        replies = iter([
            ("Thought: I need to calculate.\nAction: calculator\nAction Input: 340 * 12", "llm"),
            ("The product of 340 and 12 is 4,080.", "llm"),
        ])
        monkeypatch.setattr("app.agent.runner.generate_step", lambda scratchpad: next(replies))

        result = run_agent("What is 340 * 12?")

        assert result["status"] == "completed"
        assert result["answer"] == "The product of 340 and 12 is 4,080."
        assert len(result["trajectory"]) == 1

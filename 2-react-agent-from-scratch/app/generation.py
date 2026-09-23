"""
Generates the next ReAct step (Thought/Action/Action Input, or
Thought/Final Answer) using a real LLM (Groq), so the agent genuinely
reasons about which tool to use rather than picking one via keyword
matching. Falls back to a rule-based decision maker if GROQ_API_KEY is
not set, so the agent still works with zero API keys for quick demos.
"""
import os
import re

SYSTEM_PROMPT_TEMPLATE = """You are a placement and interview-prep assistant agent.
Investigate the user's question using the available tools before answering.

Available tools:
- calculator: evaluates a math expression, e.g. "340 * 12"
- lookup: looks up a known fact, e.g. "Berlin population"
- calculate_cgpa: input "grade_point,credits;grade_point,credits" pairs
- check_eligibility: input "cgpa,min_required" - checks if cgpa meets a threshold
- check_resume_length: input the resume text - flags length against a one-page guideline
- complexity_lookup: input an algorithm/data-structure name, e.g. "binary search"

For a tool call, respond exactly as:
Thought: <brief reason for the next action>
Action: <tool name>
Action Input: <single tool argument>

After receiving an Observation, either call another tool or finish with:
Thought: <brief conclusion>
Final Answer: <grounded answer>

If a tool call was blocked and you see "Blocked: <reason>" as an
observation, do not retry the same blocked action — explain the
situation in your Final Answer instead.

Do not invent tool results. Only use what an Observation actually gave you.
"""


def generate_step(scratchpad: str) -> str:
    api_key = os.getenv("GROQ_API_KEY")
    if api_key:
        try:
            result = _generate_with_groq(scratchpad, api_key)
            if result.strip():
                return result
        except Exception:
            pass
    return _rule_based_fallback(scratchpad)


def _generate_with_groq(scratchpad: str, api_key: str) -> str:
    from groq import Groq

    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT_TEMPLATE},
            {"role": "user", "content": scratchpad},
        ],
        temperature=0.1,
        max_tokens=1024,
        reasoning_effort="low",
    )
    content = response.choices[0].message.content
    return content.strip() if content else ""


def _rule_based_fallback(scratchpad: str) -> str:
    if "Blocked:" in scratchpad:
        blocked_reason = scratchpad.rsplit("Blocked:", 1)[1].strip()
        return f"Thought: That action was blocked.\nFinal Answer: I could not complete this because: {blocked_reason}"

    if "Observation:" in scratchpad:
        obs = scratchpad.rsplit("Observation:", 1)[1].strip()
        return f"Thought: I have the result.\nFinal Answer: {obs}"

    question = scratchpad.split("Question:", 1)[-1].strip()
    q = question.lower()

    if "complexity" in q or "big o" in q or "time complexity" in q:
        match = re.search(r"(?:of|for)\s+([a-z ]+?)(?:\?|$)", q)
        arg = match.group(1).strip() if match else q
        return f"Thought: I need to look up algorithm complexity.\nAction: complexity_lookup\nAction Input: {arg}"
    if "resume" in q and ("length" in q or "word" in q or "long" in q or "one page" in q):
        return f"Thought: I need to check resume length.\nAction: check_resume_length\nAction Input: {question}"
    if "cgpa" in q and ";" in question:
        match = re.search(r"[\d.,; ]+$", question)
        arg = match.group().strip() if match else question
        return f"Thought: I need to calculate CGPA.\nAction: calculate_cgpa\nAction Input: {arg}"
    if "eligib" in q:
        numbers = re.findall(r"\d+\.?\d*", question)
        arg = f"{numbers[0]},{numbers[1]}" if len(numbers) >= 2 else "0,0"
        return f"Thought: I need to check eligibility.\nAction: check_eligibility\nAction Input: {arg}"
    if any(op in question for op in ["+", "-", "*", "/"]):
        match = re.search(r"[-+*/0-9. ]{3,}", question)
        arg = match.group().strip() if match else question
        return f"Thought: I need to calculate.\nAction: calculator\nAction Input: {arg}"

    return "Thought: I can answer directly.\nFinal Answer: I don't have a tool for this question."

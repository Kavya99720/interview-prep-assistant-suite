"""
Generates a grounded answer from retrieved context using a real LLM
(Groq — free tier, fast, matches the stack used in other portfolio
projects). Falls back to extractive answering if GROQ_API_KEY is not
set, so the pipeline still works with zero API keys for quick demos.
"""
import os


def generate_answer(question: str, context: str, citation_map: dict) -> str:
    api_key = os.getenv("GROQ_API_KEY")
    if api_key and context.strip():
        try:
            result = _generate_with_groq(question, context, citation_map, api_key)
            if result.strip():
                return result
        except Exception:
            pass
    return _extractive_fallback(citation_map)


def _generate_with_groq(question: str, context: str, citation_map: dict, api_key: str) -> str:
    from groq import Groq

    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    available_tags = ", ".join(f"[{tag}]" for tag in citation_map.keys())
    system_prompt = (
        "You answer questions using only the provided context. "
        f"You must cite every factual claim using one of these EXACT tags: {available_tags}. "
        "Do not invent, shorten, or reformat a tag — copy it exactly as shown. "
        "If the context does not contain the answer, say exactly: "
        "I don't know based on the provided context."
    )

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
        temperature=0.1,
        max_tokens=1024,
        reasoning_effort="low",
    )
    content = response.choices[0].message.content
    return content.strip() if content else ""


def _extractive_fallback(citation_map: dict) -> str:
    if not citation_map:
        return "I don't know based on the provided context."
    tag, chunk = next(iter(citation_map.items()))
    return f"{chunk['text']} [{tag}]"

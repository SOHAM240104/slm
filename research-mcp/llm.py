"""LLM helpers for summaries and wow features (Gemini)."""

import json

from config import GOOGLE_API_KEY, LLM_MODEL


def llm_available() -> bool:
    return bool(GOOGLE_API_KEY)


def call_llm(system: str, user: str, json_mode: bool = False) -> str:
    if not llm_available():
        return _fallback_response(user, json_mode)

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=GOOGLE_API_KEY)
    config_kwargs = {
        "system_instruction": system,
        "temperature": 0.3,
    }
    if json_mode:
        config_kwargs["response_mime_type"] = "application/json"

    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=user,
        config=types.GenerateContentConfig(**config_kwargs),
    )
    return response.text or ""


def _fallback_response(user: str, json_mode: bool) -> str:
    if json_mode:
        return json.dumps(
            {
                "summary": "Demo summary based on retrieved interview evidence. Set GOOGLE_API_KEY for live LLM output.",
                "themes": ["password reset friction", "checkout abandonment"],
                "recommendations": ["Improve error messaging", "Reduce verification steps"],
            }
        )
    return (
        "Demo response (set GOOGLE_API_KEY in research-mcp/.env for live Gemini output).\n\n"
        f"Based on the evidence provided:\n{user[:1500]}\n\n"
        "Key themes include onboarding friction, payment failures, and search relevance issues."
    )

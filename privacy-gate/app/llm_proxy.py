"""Gemini calls after local redaction."""

from __future__ import annotations

import time

from app import config
from app.schemas import ChatMessage


def build_messages(redacted_messages: list[ChatMessage]) -> list[dict[str, str]]:
    system = config.CHAT_SYSTEM_PROMPT
    out: list[dict[str, str]] = [{"role": "system", "content": system}]
    for m in redacted_messages:
        if m.role != "system":
            out.append({"role": m.role, "content": m.content})
    return out


def call_gemini(messages: list[dict[str, str]]) -> tuple[str, float]:
    if not config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not set")

    from google import genai
    from google.genai import types

    t0 = time.perf_counter()
    client = genai.Client(api_key=config.GEMINI_API_KEY)

    contents: list[types.Content] = []
    system_lines: list[str] = []
    for m in messages:
        if m["role"] == "system":
            system_lines.append(m["content"])
        elif m["role"] == "assistant":
            contents.append(types.Content(role="model", parts=[types.Part(text=m["content"])]))
        else:
            contents.append(types.Content(role="user", parts=[types.Part(text=m["content"])]))

    gen_config = None
    if system_lines:
        gen_config = types.GenerateContentConfig(system_instruction="\n".join(system_lines))

    response = client.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=contents,
        config=gen_config,
    )
    return response.text or "", round((time.perf_counter() - t0) * 1000, 2)

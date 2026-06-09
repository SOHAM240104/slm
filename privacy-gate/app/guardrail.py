"""SLM guardrail via Ollama."""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any

import httpx

from app import config
from app.schemas import Action, InterceptResponse

logger = logging.getLogger(__name__)

_PROMPT_CACHE: str | None = None


class OllamaUnavailableError(RuntimeError):
    pass


def _load_system_prompt() -> str:
    global _PROMPT_CACHE
    if _PROMPT_CACHE is not None:
        return _PROMPT_CACHE
    path = config.GUARDRAIL_PROMPT_PATH
    _PROMPT_CACHE = (
        path.read_text(encoding="utf-8")
        if path.exists()
        else 'Return JSON: {"action","redacted_text","entities","blocked_reason"}.'
    )
    return _PROMPT_CACHE


def ollama_available() -> bool:
    try:
        return httpx.get(f"{config.OLLAMA_BASE_URL}/api/tags", timeout=2.0).status_code == 200
    except Exception:
        return False


def _parse_json(raw: str) -> dict[str, Any]:
    text = raw.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if m:
        text = m.group(1).strip()
    i, j = text.find("{"), text.rfind("}")
    if i >= 0 and j > i:
        text = text[i : j + 1]
    return json.loads(text)


def _entity_counts(entities: list[dict], redacted: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for ent in entities:
        if isinstance(ent, dict):
            k = str(ent.get("type", "UNKNOWN"))
            counts[k] = counts.get(k, 0) + 1
    if counts:
        return counts
    for m in re.finditer(r"\[([A-Z_]+)\]", redacted):
        k = m.group(1)
        counts[k] = counts.get(k, 0) + 1
    return counts


def run_guardrail(text: str) -> InterceptResponse:
    if not ollama_available():
        raise OllamaUnavailableError(
            f"Ollama unavailable at {config.OLLAMA_BASE_URL}. "
            f"Run `ollama serve` and pull {config.OLLAMA_MODEL}."
        )

    t0 = time.perf_counter()
    payload = {
        "model": config.OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": _load_system_prompt()},
            {"role": "user", "content": f"Analyze and redact:\n\n{text}"},
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
    }

    try:
        with httpx.Client(timeout=config.OLLAMA_TIMEOUT_SEC) as client:
            r = client.post(f"{config.OLLAMA_BASE_URL}/api/chat", json=payload)
            r.raise_for_status()
            parsed = _parse_json(r.json().get("message", {}).get("content", ""))
    except OllamaUnavailableError:
        raise
    except Exception as e:
        logger.exception("SLM guardrail failed")
        raise OllamaUnavailableError(f"SLM guardrail failed: {e}") from e

    action: Action = parsed.get("action", "pass")
    if action not in ("pass", "warn", "redact", "block"):
        action = "redact"

    entities = [e for e in (parsed.get("entities") or []) if isinstance(e, dict)]
    blocked_reason = parsed.get("blocked_reason")

    if action == "block":
        redacted_text = parsed.get("redacted_text") or ""
    elif action in ("redact", "warn"):
        redacted_text = parsed.get("redacted_text") or text
    else:
        redacted_text = text

    return InterceptResponse(
        action=action,
        redacted_text=redacted_text,
        entity_counts=_entity_counts(entities, redacted_text),
        latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        blocked_reason=blocked_reason if action == "block" else None,
    )

"""Environment configuration."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY") or None
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:3b")
OLLAMA_TIMEOUT_SEC: float = float(os.getenv("OLLAMA_TIMEOUT_SEC", "120"))
GUARDRAIL_PROMPT_PATH: Path = Path(
    os.getenv("GUARDRAIL_PROMPT_PATH", str(ROOT_DIR / "prompts" / "guardrail_system.txt"))
)

LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

AGENTOPS_API_KEY: str | None = os.getenv("AGENTOPS_API_KEY") or None

CHAT_SYSTEM_PROMPT: str = os.getenv(
    "CHAT_SYSTEM_PROMPT",
    "You are a helpful assistant. User messages were privacy-scrubbed locally; "
    "placeholders like [EMAIL] replaced sensitive values.",
)


def llm_configured() -> bool:
    return bool(GEMINI_API_KEY)

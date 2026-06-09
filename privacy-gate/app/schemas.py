"""Pydantic models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Action = Literal["pass", "warn", "redact", "block"]


class InterceptRequest(BaseModel):
    text: str


class InterceptResponse(BaseModel):
    action: Action
    redacted_text: str
    entity_counts: dict[str, int] = Field(default_factory=dict)
    latency_ms: float
    blocked_reason: str | None = None


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]


class ChatResponse(BaseModel):
    action: Action
    assistant_message: str
    entity_counts: dict[str, int] = Field(default_factory=dict)
    latency_ms: float
    redacted_text: str | None = None


class HealthResponse(BaseModel):
    status: str
    ollama_available: bool
    ollama_model: str | None = None
    llm_configured: bool
    agentops_enabled: bool = False

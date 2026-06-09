"""Privacy Gate API."""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse

from app import agentops, config
from app.guardrail import OllamaUnavailableError, ollama_available, run_guardrail
from app.llm_proxy import build_messages, call_gemini
from app.schemas import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    HealthResponse,
    InterceptRequest,
    InterceptResponse,
)

logging.basicConfig(level=config.LOG_LEVEL)
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    agentops.init()
    yield


app = FastAPI(title="Privacy Gate", version="0.1.0", lifespan=lifespan)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    ollama_up = ollama_available()
    return HealthResponse(
        status="ok" if ollama_up else "degraded",
        ollama_available=ollama_up,
        ollama_model=config.OLLAMA_MODEL if ollama_up else None,
        llm_configured=config.llm_configured(),
        agentops_enabled=agentops.enabled(),
    )


@app.post("/v1/intercept", response_model=InterceptResponse)
def intercept(body: InterceptRequest) -> InterceptResponse:
    with agentops.trace("intercept"):
        try:
            result = run_guardrail(body.text)
        except OllamaUnavailableError as e:
            raise HTTPException(status_code=503, detail=str(e)) from e
        agentops.record_guardrail(result)
        return result


@app.post("/v1/chat", response_model=ChatResponse)
def chat(body: ChatRequest) -> ChatResponse | JSONResponse:
    if not config.llm_configured():
        raise HTTPException(status_code=503, detail="GEMINI_API_KEY not set")

    t0 = time.perf_counter()
    combined = "\n".join(m.content for m in body.messages if m.role == "user")

    with agentops.trace("chat"):
        try:
            guard = run_guardrail(combined)
        except OllamaUnavailableError as e:
            raise HTTPException(status_code=503, detail=str(e)) from e

        agentops.record_guardrail(guard)

        if guard.action == "block":
            return JSONResponse(
                status_code=403,
                content={
                    "action": "block",
                    "blocked_reason": guard.blocked_reason or "Blocked by SLM guardrail",
                    "entity_counts": guard.entity_counts,
                    "latency_ms": guard.latency_ms,
                },
            )

        redacted_messages = [
            ChatMessage(role=m.role, content=guard.redacted_text if m.role == "user" else m.content)
            for m in body.messages
        ]

        try:
            reply, llm_ms = call_gemini(build_messages(redacted_messages))
        except Exception as e:
            logger.exception("Gemini call failed")
            raise HTTPException(status_code=502, detail=str(e)) from e

        agentops.record_llm(guard.redacted_text, llm_ms)

        return ChatResponse(
            action=guard.action,
            assistant_message=reply,
            entity_counts=guard.entity_counts,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            redacted_text=guard.redacted_text,
        )


@app.get("/")
def root():
    return RedirectResponse(url="/chat")


@app.get("/chat")
def chat_ui():
    return FileResponse(STATIC_DIR / "chat.html")

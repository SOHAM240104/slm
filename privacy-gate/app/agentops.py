"""Optional AgentOps tracing (no-op when AGENTOPS_API_KEY unset)."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from app import config
from app.schemas import InterceptResponse

_active = False


def enabled() -> bool:
    return bool(config.AGENTOPS_API_KEY)


def init() -> bool:
    global _active
    if not enabled():
        return False
    try:
        import agentops

        agentops.init(
            api_key=config.AGENTOPS_API_KEY,
            auto_start_session=False,
            instrument_llm_calls=False,
            fail_safe=True,
        )
        _active = True
        return True
    except Exception:
        return False


@contextmanager
def trace(name: str) -> Iterator[None]:
    if not _active:
        yield
        return
    import agentops

    ctx = agentops.start_trace(trace_name=name)
    try:
        yield
        agentops.end_trace(ctx, agentops.SUCCESS)
    except Exception:
        agentops.end_trace(ctx, agentops.ERROR)
        raise


def record_guardrail(result: InterceptResponse) -> None:
    if not _active:
        return
    try:
        from agentops.sdk.core import tracer

        attrs: dict = {
            "privacy_gate.action": result.action,
            "privacy_gate.entity_counts": str(result.entity_counts),
            "privacy_gate.latency_ms": result.latency_ms,
        }
        if result.redacted_text and result.action != "block":
            attrs["privacy_gate.redacted_text"] = result.redacted_text[:2000]
        span, _, token = tracer.make_span("slm_guardrail", "guardrail", attributes=attrs)
        tracer.finalize_span(span, token)
    except Exception:
        pass


def record_llm(redacted_text: str, latency_ms: float) -> None:
    if not _active:
        return
    try:
        from agentops.sdk.core import tracer

        span, _, token = tracer.make_span(
            "cloud_llm",
            "tool",
            attributes={
                "privacy_gate.redacted_query": redacted_text[:2000],
                "privacy_gate.llm_latency_ms": latency_ms,
            },
        )
        tracer.finalize_span(span, token)
    except Exception:
        pass

"""Shared evidence retrieval for wow tools and agent pipeline."""

import json

from config import MIN_EVIDENCE_COUNT
from db.queries import search_quotes
from db.session import get_session
from search.semantic import hybrid_search


def retrieve_evidence(
    project_id: str | None = None,
    query: str = "",
    limit: int = 12,
) -> dict:
    semantic = hybrid_search(query, project_id=project_id, limit=limit)
    with get_session() as session:
        quotes = search_quotes(session, query=query or None, project_id=project_id, limit=limit)

    evidence = []
    seen = set()
    for item in semantic:
        key = (item.get("transcript_id"), (item.get("text") or "")[:60])
        if key in seen:
            continue
        seen.add(key)
        evidence.append(item)
    for q in quotes:
        key = (q.get("transcript_id"), (q.get("note_text") or "")[:60])
        if key in seen:
            continue
        seen.add(key)
        evidence.append(
            {
                "text": q.get("note_text"),
                "transcript_id": q.get("transcript_id"),
                "project_id": q.get("project_id"),
                "start_ms": q.get("from_ms"),
                "end_ms": q.get("to_ms"),
                "tags": q.get("tags"),
                "source_ref": q.get("source_ref"),
            }
        )

    if len(evidence) < MIN_EVIDENCE_COUNT and query:
        with get_session() as session:
            fallback = search_quotes(session, project_id=project_id, limit=limit)
        for q in fallback:
            key = (q.get("transcript_id"), (q.get("note_text") or "")[:60])
            if key not in seen:
                seen.add(key)
                evidence.append(
                    {
                        "text": q.get("note_text"),
                        "transcript_id": q.get("transcript_id"),
                        "project_id": q.get("project_id"),
                        "start_ms": q.get("from_ms"),
                        "end_ms": q.get("to_ms"),
                        "tags": q.get("tags"),
                        "source_ref": q.get("source_ref"),
                    }
                )

    source_refs = [e.get("source_ref") for e in evidence if e.get("source_ref")]
    return {
        "query": query,
        "project_id": project_id,
        "evidence_count": len(evidence),
        "evidence": evidence[:limit],
        "source_refs": source_refs[:limit],
    }


def evidence_to_context(evidence: list[dict]) -> str:
    lines = []
    for i, e in enumerate(evidence, 1):
        text = e.get("text") or e.get("note_text") or ""
        ref = e.get("source_ref") or {}
        lines.append(
            f"[{i}] transcript={e.get('transcript_id')} annotation={ref.get('annotation_id')} "
            f"tags={e.get('tags')} text={text}"
        )
    return "\n".join(lines)


def require_evidence(result: dict) -> None:
    if result["evidence_count"] < MIN_EVIDENCE_COUNT:
        raise ValueError(
            f"Insufficient evidence ({result['evidence_count']} found, need {MIN_EVIDENCE_COUNT}). "
            "Try a broader query or different project."
        )

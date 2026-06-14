"""Content MCP tool implementations."""

import json

from db.queries import get_clip, get_transcript_detail, search_quotes
from db.session import get_session
from search.semantic import hybrid_search


def tool_get_transcript(transcript_id: str) -> str:
    with get_session() as session:
        detail = get_transcript_detail(session, transcript_id)
    if not detail:
        return json.dumps({"error": f"Transcript not found: {transcript_id}"})
    return json.dumps(detail, indent=2)


def tool_search_quotes(
    query: str = "",
    project_id: str = "",
    tag: str = "",
    limit: int = 20,
) -> str:
    with get_session() as session:
        quotes = search_quotes(
            session,
            query=query or None,
            project_id=project_id or None,
            tag=tag or None,
            limit=limit,
        )
    return json.dumps({"quotes": quotes, "count": len(quotes), "source_refs": [q["source_ref"] for q in quotes]}, indent=2)


def tool_semantic_search(query: str, project_id: str = "", limit: int = 10) -> str:
    hits = hybrid_search(query, project_id=project_id or None, limit=limit)
    return json.dumps(
        {
            "results": hits,
            "count": len(hits),
            "source_refs": [h.get("source_ref") for h in hits if h.get("source_ref")],
        },
        indent=2,
    )


def tool_get_clip(annotation_id: str = "", transcript_id: str = "") -> str:
    with get_session() as session:
        clip = get_clip(
            session,
            annotation_id=annotation_id or None,
            transcript_id=transcript_id or None,
        )
    if not clip:
        return json.dumps({"error": "Clip not found"})
    return json.dumps(clip, indent=2)

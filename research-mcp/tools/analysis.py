"""Analysis MCP tool implementations."""

import json

from db.models import Transcript
from db.queries import get_project_by_name, list_themes, save_search_history, save_summary, search_quotes
from db.session import get_session
from llm import call_llm
from tools.evidence import evidence_to_context, retrieve_evidence


def tool_compare_interviews(transcript_ids: str, focus: str = "") -> str:
    ids = [t.strip() for t in transcript_ids.split(",") if t.strip()]
    if len(ids) < 2:
        return json.dumps({"error": "Provide at least 2 comma-separated transcript IDs"})

    comparison = []
    with get_session() as session:
        for tid in ids:
            tr = session.query(Transcript).filter(Transcript.id == tid).first()
            if not tr:
                comparison.append({"transcript_id": tid, "error": "not found"})
                continue
            quotes = search_quotes(session, project_id=tr.project_id, limit=5)
            comparison.append(
                {
                    "transcript_id": tid,
                    "participant": tr.user_name,
                    "project_id": tr.project_id,
                    "sample_quotes": quotes[:3],
                    "source_refs": [q["source_ref"] for q in quotes[:3]],
                }
            )

    if focus:
        evidence = retrieve_evidence(query=focus, limit=8)
        comparison.append({"focus_evidence": evidence["evidence"], "source_refs": evidence["source_refs"]})

    return json.dumps({"comparison": comparison}, indent=2)


def tool_generate_summary(
    transcript_id: str = "",
    project_id: str = "",
    focus: str = "",
) -> str:
    query = focus or "key themes and pain points"
    evidence = retrieve_evidence(project_id=project_id or None, query=query, limit=15)
    context = evidence_to_context(evidence["evidence"])

    summary_text = call_llm(
        "You are a UX research analyst. Summarize interview evidence with clear themes. Cite evidence indices.",
        f"Summarize the following interview evidence:\n{context}",
    )
    summary_short = summary_text.split("\n")[0][:200]

    with get_session() as session:
        saved = save_summary(
            session,
            summary_text=summary_text,
            summary_short=summary_short,
            transcript_id=transcript_id or None,
            project_id=project_id or None,
        )
        save_search_history(session, query=query, ai_summary=summary_short, filters={"project_id": project_id})
        summary_id = saved.id

    return json.dumps(
        {
            "summary_id": summary_id,
            "summary": summary_text,
            "summary_short": summary_short,
            "source_refs": evidence["source_refs"],
        },
        indent=2,
    )


def tool_create_report(project_id: str = "", project_name: str = "", focus: str = "") -> str:
    with get_session() as session:
        if not project_id and project_name:
            proj = get_project_by_name(session, project_name)
            project_id = proj.id if proj else ""
        themes = list_themes(session, project_id or None)

    query = focus or "pain points and recommendations"
    evidence = retrieve_evidence(project_id=project_id or None, query=query, limit=20)
    context = evidence_to_context(evidence["evidence"])
    theme_names = [t["name"] for t in themes[:8]]

    report_md = call_llm(
        "Write a markdown UX research report with: Executive Summary, Key Themes, Supporting Quotes, Recommendations. "
        "Every claim must reference evidence indices like [1], [2].",
        f"Project ID: {project_id}\nThemes: {theme_names}\nEvidence:\n{context}",
    )

    return json.dumps(
        {
            "project_id": project_id,
            "format": "markdown",
            "report": report_md,
            "themes": theme_names,
            "source_refs": evidence["source_refs"],
        },
        indent=2,
    )

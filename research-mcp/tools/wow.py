"""Wow-feature MCP tool implementations."""

import json

from db.queries import get_project_by_name, theme_timeline_data
from db.session import get_session
from llm import call_llm
from tools.evidence import evidence_to_context, require_evidence, retrieve_evidence


def _resolve_project_id(project_id: str = "", project_name: str = "") -> str:
    if project_id:
        return project_id
    if project_name:
        with get_session() as session:
            proj = get_project_by_name(session, project_name)
            if proj:
                return proj.id
    return ""


def tool_compare_projects(project_a: str, project_b: str, topic: str = "") -> str:
    with get_session() as session:
        pa = get_project_by_name(session, project_a)
        pb = get_project_by_name(session, project_b)
        if not pa or not pb:
            return json.dumps({"error": "One or both projects not found"})
        pa_id, pa_name = pa.id, pa.name
        pb_id, pb_name = pb.id, pb.name

    query = topic or "complaints and pain points"
    ev_a = retrieve_evidence(project_id=pa_id, query=query, limit=10)
    ev_b = retrieve_evidence(project_id=pb_id, query=query, limit=10)

    analysis = call_llm(
        "Compare two research projects. Output JSON with keys: shared_themes, project_a_themes, project_b_themes, summary.",
        f"Project A ({pa_name}):\n{evidence_to_context(ev_a['evidence'])}\n\n"
        f"Project B ({pb_name}):\n{evidence_to_context(ev_b['evidence'])}",
        json_mode=True,
    )
    return json.dumps(
        {
            "project_a": pa_name,
            "project_b": pb_name,
            "topic": query,
            "analysis": json.loads(analysis) if analysis.strip().startswith("{") else {"summary": analysis},
            "source_refs": ev_a["source_refs"] + ev_b["source_refs"],
        },
        indent=2,
    )


def tool_generate_personas(project_id: str = "", project_name: str = "") -> str:
    pid = _resolve_project_id(project_id, project_name)
    evidence = retrieve_evidence(project_id=pid, query="user goals frustrations workflow", limit=15)
    require_evidence(evidence)

    personas = call_llm(
        "Generate 2-4 UX personas from interview evidence. Output JSON: personas=[{name, role, goals, frustrations, quote_indices}].",
        evidence_to_context(evidence["evidence"]),
        json_mode=True,
    )
    return json.dumps(
        {
            "project_id": pid,
            "personas": json.loads(personas) if personas.strip().startswith("{") else {"raw": personas},
            "source_refs": evidence["source_refs"],
        },
        indent=2,
    )


def tool_build_journey_map(project_id: str = "", project_name: str = "") -> str:
    pid = _resolve_project_id(project_id, project_name)
    evidence = retrieve_evidence(project_id=pid, query="journey steps touchpoints onboarding checkout", limit=15)
    require_evidence(evidence)

    journey = call_llm(
        "Build a customer journey map. Output JSON: stages=[{stage, touchpoints, pains, quote_indices}].",
        evidence_to_context(evidence["evidence"]),
        json_mode=True,
    )
    return json.dumps(
        {
            "project_id": pid,
            "journey_map": json.loads(journey) if journey.strip().startswith("{") else {"raw": journey},
            "source_refs": evidence["source_refs"],
        },
        indent=2,
    )


def tool_find_contradictions(project_id: str = "", project_name: str = "", topic: str = "") -> str:
    pid = _resolve_project_id(project_id, project_name)
    evidence = retrieve_evidence(project_id=pid, query=topic or "conflicting opinions disagreement", limit=20)
    require_evidence(evidence)

    result = call_llm(
        "Find contradictions in user feedback. Output JSON: contradictions=[{topic, statement_a, statement_b, speakers}].",
        evidence_to_context(evidence["evidence"]),
        json_mode=True,
    )
    return json.dumps(
        {
            "project_id": pid,
            "topic": topic,
            "contradictions": json.loads(result) if result.strip().startswith("{") else {"raw": result},
            "source_refs": evidence["source_refs"],
        },
        indent=2,
    )


def tool_recommend_improvements(project_id: str = "", project_name: str = "") -> str:
    pid = _resolve_project_id(project_id, project_name)
    evidence = retrieve_evidence(project_id=pid, query="pain points frustrations requests", limit=20)
    require_evidence(evidence)

    recs = call_llm(
        "Recommend product improvements ranked by impact. Output JSON: recommendations=[{title, rationale, quote_indices, priority}].",
        evidence_to_context(evidence["evidence"]),
        json_mode=True,
    )
    return json.dumps(
        {
            "project_id": pid,
            "recommendations": json.loads(recs) if recs.strip().startswith("{") else {"raw": recs},
            "source_refs": evidence["source_refs"],
        },
        indent=2,
    )


def tool_generate_prd_section(project_id: str = "", project_name: str = "", feature: str = "") -> str:
    pid = _resolve_project_id(project_id, project_name)
    query = feature or "feature requirements"
    evidence = retrieve_evidence(project_id=pid, query=query, limit=15)
    require_evidence(evidence)

    prd = call_llm(
        "Write a PRD section with problem statement, user stories, acceptance criteria, and citations to evidence indices.",
        f"Feature: {feature}\nEvidence:\n{evidence_to_context(evidence['evidence'])}",
    )
    return json.dumps(
        {
            "project_id": pid,
            "feature": feature,
            "prd_section": prd,
            "source_refs": evidence["source_refs"],
        },
        indent=2,
    )


def tool_prioritize_features(project_id: str = "", project_name: str = "") -> str:
    pid = _resolve_project_id(project_id, project_name)
    evidence = retrieve_evidence(project_id=pid, query="feature requests needs wants", limit=20)
    require_evidence(evidence)

    ranked = call_llm(
        "Rank requested features by frequency and sentiment. Output JSON: features=[{name, frequency, sentiment, quote_indices}].",
        evidence_to_context(evidence["evidence"]),
        json_mode=True,
    )
    return json.dumps(
        {
            "project_id": pid,
            "features": json.loads(ranked) if ranked.strip().startswith("{") else {"raw": ranked},
            "source_refs": evidence["source_refs"],
        },
        indent=2,
    )


def tool_theme_timeline(project_id: str = "", project_name: str = "") -> str:
    pid = _resolve_project_id(project_id, project_name)
    with get_session() as session:
        timeline = theme_timeline_data(session, pid)
    return json.dumps({"project_id": pid, "theme_timeline": timeline}, indent=2)

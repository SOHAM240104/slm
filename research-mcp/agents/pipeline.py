"""Multi-agent research pipeline for orchestrated analysis."""

import json
from dataclasses import dataclass, field

from tools.analysis import tool_create_report, tool_generate_summary
from tools.content import tool_get_clip, tool_search_quotes, tool_semantic_search
from tools.discovery import tool_search_interviews, tool_search_projects


@dataclass
class AgentResult:
    answer: str
    source_refs: list = field(default_factory=list)
    steps: list = field(default_factory=list)


class RetrieverAgent:
    def run(self, query: str, project_id: str = "") -> dict:
        projects = json.loads(tool_search_projects())
        interviews = json.loads(
            tool_search_interviews(project_id=project_id, keyword=query, limit=10)
        )
        semantic = json.loads(tool_semantic_search(query, project_id=project_id, limit=10))
        return {
            "projects": projects.get("projects", []),
            "interviews": interviews.get("interviews", []),
            "semantic_results": semantic.get("results", []),
            "source_refs": semantic.get("source_refs", []),
        }


class EvidenceAgent:
    def run(self, query: str, project_id: str = "", transcript_ids: list | None = None) -> dict:
        quotes = json.loads(tool_search_quotes(query=query, project_id=project_id, limit=12))
        clips = []
        for q in quotes.get("quotes", [])[:3]:
            clip = json.loads(tool_get_clip(annotation_id=q["id"]))
            if "error" not in clip:
                clips.append(clip)
        return {
            "quotes": quotes.get("quotes", []),
            "clips": clips,
            "source_refs": quotes.get("source_refs", []),
        }


class ReportAgent:
    def run(self, query: str, project_id: str = "", project_name: str = "") -> dict:
        summary = json.loads(
            tool_generate_summary(project_id=project_id, focus=query)
        )
        report = json.loads(
            tool_create_report(project_id=project_id, project_name=project_name, focus=query)
        )
        return {
            "summary": summary.get("summary", ""),
            "summary_short": summary.get("summary_short", ""),
            "report": report.get("report", ""),
            "source_refs": list(
                {json.dumps(r, sort_keys=True) for r in (summary.get("source_refs", []) + report.get("source_refs", []))}
            ),
        }


class ResearchOrchestrator:
    def __init__(self):
        self.retriever = RetrieverAgent()
        self.evidence = EvidenceAgent()
        self.report = ReportAgent()

    def run(self, query: str, project_id: str = "", project_name: str = "") -> AgentResult:
        if not project_id and project_name:
            from db.queries import get_project_by_name
            from db.session import get_session

            with get_session() as session:
                proj = get_project_by_name(session, project_name)
                if proj:
                    project_id = proj.id

        steps = []
        retrieval = self.retriever.run(query, project_id)
        steps.append({"agent": "Retriever", "interviews_found": len(retrieval["interviews"])})

        evidence = self.evidence.run(query, project_id)
        steps.append({"agent": "Evidence", "quotes_found": len(evidence["quotes"])})

        report_data = self.report.run(query, project_id, project_name)
        steps.append({"agent": "Report", "status": "complete"})

        source_refs = []
        seen = set()
        for ref in evidence.get("source_refs", []) + report_data.get("source_refs", []):
            if isinstance(ref, str):
                try:
                    ref = json.loads(ref)
                except json.JSONDecodeError:
                    continue
            if not isinstance(ref, dict):
                continue
            key = json.dumps(ref, sort_keys=True)
            if key not in seen:
                seen.add(key)
                source_refs.append(ref)

        answer = report_data.get("report") or report_data.get("summary") or "No results generated."
        return AgentResult(answer=answer, source_refs=source_refs, steps=steps)

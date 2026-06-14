"""Looppanel-inspired research repository MCP server."""

import json
import os
import sys
from pathlib import Path

import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import MCP_API_KEY, PORT  # noqa: E402
from db.session import init_db  # noqa: E402
from tools.analysis import tool_compare_interviews, tool_create_report, tool_generate_summary  # noqa: E402
from tools.content import tool_get_clip, tool_get_transcript, tool_search_quotes, tool_semantic_search  # noqa: E402
from tools.discovery import tool_list_themes, tool_search_interviews, tool_search_projects  # noqa: E402
from tools.wow import (  # noqa: E402
    tool_build_journey_map,
    tool_compare_projects,
    tool_find_contradictions,
    tool_generate_personas,
    tool_generate_prd_section,
    tool_prioritize_features,
    tool_recommend_improvements,
    tool_theme_timeline,
)

init_db()

mcp = FastMCP(
    "research",
    instructions=(
        "Qualitative research repository inspired by Looppanel. "
        "Search interviews, quotes, themes, and generate grounded research reports. "
        "Always cite source_refs (transcript_id, annotation_id, timestamps)."
    ),
    stateless_http=True,
    host="0.0.0.0",
    port=PORT,
)

API_KEY = MCP_API_KEY


class BearerTokenMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if API_KEY and request.url.path.startswith("/mcp"):
            if request.method == "OPTIONS":
                return await call_next(request)
            auth = request.headers.get("Authorization", "")
            if auth != f"Bearer {API_KEY}":
                return JSONResponse({"error": "unauthorized"}, status_code=401)
        return await call_next(request)


# ── Core tools ─────────────────────────────────────────────────────────


@mcp.tool()
def search_projects(query: str = "") -> str:
    """Search research projects by name or emoji."""
    return tool_search_projects(query)


@mcp.tool()
def search_interviews(
    project_id: str = "",
    participant: str = "",
    keyword: str = "",
    limit: int = 20,
) -> str:
    """Search interview transcripts by project, participant, or keyword."""
    return tool_search_interviews(project_id, participant, keyword, limit)


@mcp.tool()
def get_transcript(transcript_id: str) -> str:
    """Get full transcript with segments and linked annotations."""
    return tool_get_transcript(transcript_id)


@mcp.tool()
def search_quotes(
    query: str = "",
    project_id: str = "",
    tag: str = "",
    limit: int = 20,
) -> str:
    """Search annotated quotes by keyword or theme tag."""
    return tool_search_quotes(query, project_id, tag, limit)


@mcp.tool()
def semantic_search(query: str, project_id: str = "", limit: int = 10) -> str:
    """Semantic + keyword hybrid search over transcript chunks and quotes."""
    return tool_semantic_search(query, project_id, limit)


@mcp.tool()
def compare_interviews(transcript_ids: str, focus: str = "") -> str:
    """Compare themes and quotes across comma-separated transcript IDs."""
    return tool_compare_interviews(transcript_ids, focus)


@mcp.tool()
def generate_summary(
    transcript_id: str = "",
    project_id: str = "",
    focus: str = "",
) -> str:
    """Generate a grounded LLM summary from interview evidence."""
    return tool_generate_summary(transcript_id, project_id, focus)


@mcp.tool()
def create_report(
    project_id: str = "",
    project_name: str = "",
    focus: str = "",
) -> str:
    """Create a markdown research report with themes, quotes, and recommendations."""
    return tool_create_report(project_id, project_name, focus)


@mcp.tool()
def list_themes(project_id: str = "") -> str:
    """List theme tags with quote counts and sample citations."""
    return tool_list_themes(project_id)


@mcp.tool()
def get_clip(annotation_id: str = "", transcript_id: str = "") -> str:
    """Get video clip metadata (media_url, timestamps, quote) for an annotation."""
    return tool_get_clip(annotation_id, transcript_id)


# ── Wow tools ──────────────────────────────────────────────────────────


@mcp.tool()
def compare_projects(project_a: str, project_b: str, topic: str = "") -> str:
    """Compare complaints/themes between two projects with supporting quotes."""
    return tool_compare_projects(project_a, project_b, topic)


@mcp.tool()
def generate_personas(project_id: str = "", project_name: str = "") -> str:
    """Generate UX personas grounded in interview evidence."""
    return tool_generate_personas(project_id, project_name)


@mcp.tool()
def build_journey_map(project_id: str = "", project_name: str = "") -> str:
    """Build a customer journey map from transcript evidence."""
    return tool_build_journey_map(project_id, project_name)


@mcp.tool()
def find_contradictions(project_id: str = "", project_name: str = "", topic: str = "") -> str:
    """Find conflicting user statements within a project."""
    return tool_find_contradictions(project_id, project_name, topic)


@mcp.tool()
def recommend_improvements(project_id: str = "", project_name: str = "") -> str:
    """Recommend product improvements ranked by impact with quote support."""
    return tool_recommend_improvements(project_id, project_name)


@mcp.tool()
def generate_prd_section(project_id: str = "", project_name: str = "", feature: str = "") -> str:
    """Write a PRD section from research evidence."""
    return tool_generate_prd_section(project_id, project_name, feature)


@mcp.tool()
def prioritize_features(project_id: str = "", project_name: str = "") -> str:
    """Rank requested features by frequency and sentiment."""
    return tool_prioritize_features(project_id, project_name)


@mcp.tool()
def theme_timeline(project_id: str = "", project_name: str = "") -> str:
    """Show how theme frequency evolved over time."""
    return tool_theme_timeline(project_id, project_name)


# ── Resources ──────────────────────────────────────────────────────────


@mcp.resource("research://about")
def about() -> str:
    return json.dumps(
        {
            "name": "Research MCP",
            "description": "Looppanel-inspired qualitative research repository",
            "tools": [
                "search_projects", "search_interviews", "get_transcript", "search_quotes",
                "semantic_search", "compare_interviews", "generate_summary", "create_report",
                "list_themes", "get_clip", "compare_projects", "generate_personas",
                "build_journey_map", "find_contradictions", "recommend_improvements",
                "generate_prd_section", "prioritize_features", "theme_timeline",
            ],
        },
        indent=2,
    )


# ── Agentic prompts ────────────────────────────────────────────────────


@mcp.prompt(title="Research analyst")
def research_analyst(query: str, project_name: str = "") -> str:
    """Orchestrate a full research analysis with citations."""
    return (
        f"You are a UX research analyst. Answer: {query}\n"
        f"Project filter: {project_name or 'all projects'}\n\n"
        "Follow this tool chain:\n"
        "1) search_projects — find relevant project\n"
        "2) search_interviews — list matching interviews\n"
        "3) semantic_search — retrieve relevant chunks\n"
        "4) search_quotes — collect annotated quotes\n"
        "5) generate_summary — synthesize findings\n"
        "6) create_report — produce final markdown report\n\n"
        "Rules:\n"
        "- Every claim MUST cite source_refs (transcript_id, annotation_id, start_ms)\n"
        "- Prefer direct quotes over paraphrasing\n"
        "- Structure output: Executive Summary, Key Themes, Evidence, Recommendations"
    )


@mcp.prompt(title="Pain points by project")
def pain_points_by_project(project_name: str) -> str:
    """Find and summarize pain points for a project."""
    return (
        f"Analyze pain points for project: {project_name}\n\n"
        "Tool chain:\n"
        "1) search_projects — resolve project\n"
        "2) list_themes — get theme tags\n"
        "3) semantic_search with queries like 'frustration', 'confusing', 'failed'\n"
        "4) search_quotes — collect evidence\n"
        "5) get_clip — attach timestamps for top quotes\n\n"
        "Output: ranked pain points with quotes and video timestamps."
    )


@mcp.prompt(title="Cross project comparison")
def cross_project_comparison(project_a: str, project_b: str, topic: str = "") -> str:
    """Compare feedback across two projects."""
    return (
        f"Compare {project_a} vs {project_b}"
        f"{f' on topic: {topic}' if topic else ''}.\n\n"
        "Tool chain:\n"
        "1) search_projects — verify both projects\n"
        "2) semantic_search per project\n"
        "3) compare_projects — thematic diff\n"
        "4) compare_interviews — sample transcripts from each\n"
        "5) create_report — final comparison report\n\n"
        "Highlight shared themes, unique issues, and recommendations per project."
    )


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "streamable-http")

    if transport == "stdio":
        mcp.run(transport="stdio")
    else:
        if API_KEY:
            print("Auth: Bearer token required", file=sys.stderr, flush=True)
        else:
            print("Auth: disabled (set MCP_API_KEY to enable)", file=sys.stderr, flush=True)
        print(f"Research MCP: http://0.0.0.0:{PORT}/mcp", file=sys.stderr, flush=True)

        app = mcp.streamable_http_app()
        app.add_middleware(BearerTokenMiddleware)
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
        )
        uvicorn.run(app, host=mcp.settings.host, port=mcp.settings.port)

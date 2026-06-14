"""Discovery MCP tool implementations."""

import json

from db.queries import list_themes, search_interviews, search_projects
from db.session import get_session


def tool_search_projects(query: str = "") -> str:
    with get_session() as session:
        results = search_projects(session, query or None)
    return json.dumps({"projects": results, "count": len(results)}, indent=2)


def tool_search_interviews(
    project_id: str = "",
    participant: str = "",
    keyword: str = "",
    limit: int = 20,
) -> str:
    with get_session() as session:
        results = search_interviews(
            session,
            project_id=project_id or None,
            participant=participant or None,
            keyword=keyword or None,
            limit=limit,
        )
    return json.dumps({"interviews": results, "count": len(results)}, indent=2)


def tool_list_themes(project_id: str = "") -> str:
    with get_session() as session:
        themes = list_themes(session, project_id or None)
    return json.dumps({"themes": themes, "count": len(themes)}, indent=2)

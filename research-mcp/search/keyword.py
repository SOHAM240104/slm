"""Keyword search via SQLite FTS5."""

from db.queries import fts_search
from db.session import get_session


def keyword_search(query: str, project_id: str | None = None, limit: int = 20) -> list[dict]:
    terms = " OR ".join(f'"{t}"' for t in query.split() if t.strip())
    if not terms:
        return []
    with get_session() as session:
        return fts_search(session, terms, project_id=project_id, limit=limit)

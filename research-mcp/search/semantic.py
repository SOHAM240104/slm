"""Semantic search via Chroma + local MiniLM embeddings."""

import chromadb

from config import CHROMA_DIR
from search.embeddings import get_embedding_function


def _get_client():
    return chromadb.PersistentClient(path=CHROMA_DIR)


def semantic_search(
    query: str,
    project_id: str | None = None,
    limit: int = 10,
    collection: str = "transcript_chunks",
) -> list[dict]:
    client = _get_client()
    ef = get_embedding_function()
    try:
        col = client.get_collection(collection, embedding_function=ef)
    except Exception:
        return []

    where = {"project_id": project_id} if project_id else None
    results = col.query(query_texts=[query], n_results=limit, where=where, include=["documents", "metadatas", "distances"])

    hits = []
    if not results or not results.get("ids"):
        return hits

    for i, doc_id in enumerate(results["ids"][0]):
        meta = results["metadatas"][0][i] or {}
        hits.append(
            {
                "id": doc_id,
                "text": results["documents"][0][i],
                "score": 1 - (results["distances"][0][i] if results.get("distances") else 0),
                "transcript_id": meta.get("transcript_id"),
                "project_id": meta.get("project_id"),
                "start_ms": meta.get("start_ms"),
                "end_ms": meta.get("end_ms"),
                "tags": meta.get("tags"),
                "entity_type": meta.get("entity_type", collection),
                "source_ref": {
                    "transcript_id": meta.get("transcript_id"),
                    "annotation_id": doc_id if meta.get("entity_type") == "annotation" else None,
                    "start_ms": meta.get("start_ms"),
                    "end_ms": meta.get("end_ms"),
                },
            }
        )
    return hits


def hybrid_search(query: str, project_id: str | None = None, limit: int = 10) -> list[dict]:
    from search.keyword import keyword_search

    semantic = semantic_search(query, project_id=project_id, limit=limit)
    keyword = keyword_search(query, project_id=project_id, limit=limit)
    quotes = semantic_search(query, project_id=project_id, limit=limit, collection="annotations")

    seen = set()
    merged = []
    for hit in semantic + quotes:
        key = (hit.get("transcript_id"), hit.get("text", "")[:80])
        if key not in seen:
            seen.add(key)
            merged.append(hit)
    for hit in keyword:
        key = (hit.get("transcript_id"), hit.get("content", "")[:80])
        if key not in seen:
            seen.add(key)
            merged.append(
                {
                    "id": hit.get("entity_id"),
                    "text": hit.get("content"),
                    "transcript_id": hit.get("transcript_id"),
                    "project_id": hit.get("project_id"),
                    "entity_type": hit.get("entity_type"),
                    "source_ref": {
                        "transcript_id": hit.get("transcript_id"),
                        "annotation_id": hit.get("entity_id") if hit.get("entity_type") == "annotation" else None,
                    },
                }
            )
    return merged[:limit]

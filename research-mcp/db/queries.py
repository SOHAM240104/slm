"""Query helpers for MCP tools."""

import json
from datetime import datetime
from typing import Any

from sqlalchemy import or_, text
from sqlalchemy.orm import Session

from db.models import (
    Annotation,
    Insight,
    Project,
    SearchHistory,
    Summary,
    Tag,
    Transcript,
    TranscriptSegment,
    Workspace,
)


def project_to_dict(p: Project) -> dict[str, Any]:
    return {
        "id": p.id,
        "workspace_id": p.workspace_id,
        "name": p.name,
        "emoji": p.emoji,
        "session_count": p.session_count,
        "created_on": p.created_on.isoformat() if p.created_on else None,
    }


def transcript_to_dict(t: Transcript, include_counts: bool = False) -> dict[str, Any]:
    d = {
        "id": t.id,
        "project_id": t.project_id,
        "file_name": t.file_name,
        "user_name": t.user_name,
        "speaker_list": t.speaker_list,
        "media_url": t.media_url,
        "language": t.language,
        "created_on": t.created_on.isoformat() if t.created_on else None,
    }
    if include_counts:
        d["segment_count"] = len(t.segments) if t.segments else 0
        d["annotation_count"] = len(t.annotations) if t.annotations else 0
    return d


def annotation_to_dict(a: Annotation, transcript: Transcript | None = None) -> dict[str, Any]:
    return {
        "id": a.id,
        "transcript_id": a.transcript_id,
        "project_id": a.project_id,
        "note_text": a.note_text,
        "from_ms": a.from_ms,
        "to_ms": a.to_ms,
        "tags": a.tags.split(",") if a.tags else [],
        "type": a.type,
        "user_name": transcript.user_name if transcript else None,
        "media_url": transcript.media_url if transcript else None,
        "created_on": a.created_on.isoformat() if a.created_on else None,
    }


def source_ref(annotation: Annotation | dict) -> dict[str, Any]:
    if isinstance(annotation, dict):
        return {
            "transcript_id": annotation.get("transcript_id"),
            "annotation_id": annotation.get("id"),
            "start_ms": annotation.get("from_ms"),
            "end_ms": annotation.get("to_ms"),
        }
    return {
        "transcript_id": annotation.transcript_id,
        "annotation_id": annotation.id,
        "start_ms": annotation.from_ms,
        "end_ms": annotation.to_ms,
    }


def search_projects(session: Session, query: str | None = None) -> list[dict]:
    q = session.query(Project)
    if query:
        like = f"%{query}%"
        q = q.filter(or_(Project.name.ilike(like), Project.emoji.ilike(like)))
    return [project_to_dict(p) for p in q.order_by(Project.name).all()]


def get_project_by_name(session: Session, name: str) -> Project | None:
    return session.query(Project).filter(Project.name.ilike(name)).first()


def search_interviews(
    session: Session,
    project_id: str | None = None,
    participant: str | None = None,
    keyword: str | None = None,
    limit: int = 50,
) -> list[dict]:
    q = session.query(Transcript)
    if project_id:
        q = q.filter(Transcript.project_id == project_id)
    if participant:
        q = q.filter(Transcript.user_name.ilike(f"%{participant}%"))
    if keyword:
        like = f"%{keyword}%"
        q = q.join(TranscriptSegment, TranscriptSegment.transcript_id == Transcript.id).filter(
            or_(Transcript.file_name.ilike(like), TranscriptSegment.text.ilike(like))
        ).distinct()
    rows = q.order_by(Transcript.created_on.desc()).limit(limit).all()
    return [transcript_to_dict(t) for t in rows]


def get_transcript_detail(session: Session, transcript_id: str) -> dict | None:
    t = session.query(Transcript).filter(Transcript.id == transcript_id).first()
    if not t:
        return None
    segments = [
        {
            "id": s.id,
            "speaker": s.speaker,
            "text": s.text,
            "start_ms": s.start_ms,
            "end_ms": s.end_ms,
        }
        for s in sorted(t.segments, key=lambda x: x.start_ms)
    ]
    annotations = [
        annotation_to_dict(a, t)
        for a in sorted(t.annotations, key=lambda x: x.from_ms)
    ]
    return {
        **transcript_to_dict(t, include_counts=True),
        "segments": segments,
        "annotations": annotations,
    }


def search_quotes(
    session: Session,
    query: str | None = None,
    project_id: str | None = None,
    tag: str | None = None,
    limit: int = 20,
) -> list[dict]:
    q = session.query(Annotation, Transcript).join(
        Transcript, Transcript.id == Annotation.transcript_id
    )
    if project_id:
        q = q.filter(Annotation.project_id == project_id)
    if query:
        words = [w.strip() for w in query.split() if w.strip()]
        if len(words) > 1:
            q = q.filter(or_(*[Annotation.note_text.ilike(f"%{w}%") for w in words]))
        else:
            q = q.filter(Annotation.note_text.ilike(f"%{query}%"))
    if tag:
        q = q.filter(Annotation.tags.ilike(f"%{tag}%"))
    results = []
    for ann, tr in q.order_by(Annotation.created_on.desc()).limit(limit).all():
        d = annotation_to_dict(ann, tr)
        d["source_ref"] = source_ref(ann)
        results.append(d)
    return results


def list_themes(session: Session, project_id: str | None = None) -> list[dict]:
    q = session.query(Tag)
    if project_id:
        q = q.filter(Tag.project_id == project_id)
    themes = []
    for tag in q.order_by(Tag.name).all():
        quote_count = (
            session.query(Annotation)
            .filter(Annotation.project_id == tag.project_id)
            .filter(Annotation.tags.ilike(f"%{tag.name}%"))
            .count()
        )
        sample = search_quotes(session, tag=tag.name, project_id=tag.project_id, limit=2)
        themes.append(
            {
                "id": tag.id,
                "project_id": tag.project_id,
                "name": tag.name,
                "color": tag.color,
                "description": tag.description,
                "quote_count": quote_count,
                "sample_citations": [s["source_ref"] for s in sample],
            }
        )
    return themes


def get_clip(session: Session, annotation_id: str | None = None, transcript_id: str | None = None) -> dict | None:
    if annotation_id:
        ann = session.query(Annotation).filter(Annotation.id == annotation_id).first()
        if not ann:
            return None
        tr = session.query(Transcript).filter(Transcript.id == ann.transcript_id).first()
        return {
            "annotation_id": ann.id,
            "transcript_id": ann.transcript_id,
            "media_url": tr.media_url if tr else None,
            "start_ms": ann.from_ms,
            "end_ms": ann.to_ms,
            "quote": ann.note_text,
            "user_name": tr.user_name if tr else None,
            "source_ref": source_ref(ann),
        }
    if transcript_id:
        tr = session.query(Transcript).filter(Transcript.id == transcript_id).first()
        if not tr:
            return None
        first = sorted(tr.annotations, key=lambda x: x.from_ms)[0] if tr.annotations else None
        return {
            "transcript_id": transcript_id,
            "media_url": tr.media_url,
            "start_ms": first.from_ms if first else 0,
            "end_ms": first.to_ms if first else 0,
            "quote": first.note_text if first else "",
            "user_name": tr.user_name,
        }
    return None


def save_summary(
    session: Session,
    summary_text: str,
    summary_short: str,
    transcript_id: str | None = None,
    project_id: str | None = None,
) -> Summary:
    import uuid

    s = Summary(
        id=str(uuid.uuid4()),
        transcript_id=transcript_id,
        project_id=project_id,
        summary=summary_text,
        summary_short=summary_short,
    )
    session.add(s)
    session.flush()
    return s


def save_search_history(session: Session, query: str, ai_summary: str, filters: dict | None = None) -> None:
    import uuid

    session.add(
        SearchHistory(
            id=str(uuid.uuid4()),
            query=query,
            ai_summary=ai_summary,
            filters=json.dumps(filters or {}),
        )
    )


def get_workspace_overview(session: Session) -> dict:
    ws = session.query(Workspace).first()
    projects = session.query(Project).all()
    return {
        "workspace": {"id": ws.id, "name": ws.name, "plan": ws.plan} if ws else None,
        "project_count": len(projects),
        "transcript_count": session.query(Transcript).count(),
        "annotation_count": session.query(Annotation).count(),
        "projects": [project_to_dict(p) for p in projects],
    }


def rebuild_fts(session: Session) -> None:
    session.execute(text("DELETE FROM search_fts"))
    for seg in session.query(TranscriptSegment).all():
        session.execute(
            text(
                "INSERT INTO search_fts(entity_type, entity_id, transcript_id, project_id, content) "
                "VALUES (:etype, :eid, :tid, :pid, :content)"
            ),
            {
                "etype": "segment",
                "eid": seg.id,
                "tid": seg.transcript_id,
                "pid": session.query(Transcript).filter(Transcript.id == seg.transcript_id).first().project_id,
                "content": f"{seg.speaker}: {seg.text}",
            },
        )
    for ann in session.query(Annotation).all():
        session.execute(
            text(
                "INSERT INTO search_fts(entity_type, entity_id, transcript_id, project_id, content) "
                "VALUES (:etype, :eid, :tid, :pid, :content)"
            ),
            {
                "etype": "annotation",
                "eid": ann.id,
                "tid": ann.transcript_id,
                "pid": ann.project_id,
                "content": ann.note_text,
            },
        )


def fts_search(session: Session, query: str, project_id: str | None = None, limit: int = 20) -> list[dict]:
    sql = "SELECT entity_type, entity_id, transcript_id, project_id, content FROM search_fts WHERE search_fts MATCH :q"
    params: dict[str, Any] = {"q": query.replace('"', '""')}
    if project_id:
        sql += " AND project_id = :pid"
        params["pid"] = project_id
    sql += " LIMIT :lim"
    params["lim"] = limit
    rows = session.execute(text(sql), params).mappings().all()
    return [dict(r) for r in rows]


def theme_timeline_data(session: Session, project_id: str) -> list[dict]:
    tags = session.query(Tag).filter(Tag.project_id == project_id).all()
    timeline = []
    for tag in tags:
        anns = (
            session.query(Annotation)
            .filter(Annotation.project_id == project_id)
            .filter(Annotation.tags.ilike(f"%{tag.name}%"))
            .all()
        )
        by_month: dict[str, int] = {}
        for a in anns:
            month = (a.created_on or datetime.utcnow()).strftime("%Y-%m")
            by_month[month] = by_month.get(month, 0) + 1
        timeline.append({"theme": tag.name, "monthly_counts": by_month, "total": len(anns)})
    return timeline


def get_insights(session: Session, project_id: str) -> list[dict]:
    return [
        {"id": i.id, "text": i.text, "created_on": i.created_on.isoformat() if i.created_on else None}
        for i in session.query(Insight).filter(Insight.project_id == project_id).all()
    ]

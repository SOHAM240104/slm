"""Synthetic research data generator (Looppanel-shaped)."""

import json
import random
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "research-mcp"
sys.path.insert(0, str(ROOT))

from config import CHROMA_DIR, DATA_DIR, MEDIA_PATH  # noqa: E402
from db.models import (  # noqa: E402
    Annotation,
    Insight,
    Project,
    Tag,
    Transcript,
    TranscriptChunk,
    TranscriptSegment,
    User,
    Workspace,
)
from db.queries import rebuild_fts  # noqa: E402
from db.session import get_session, init_db  # noqa: E402

PROJECTS = [
    {"name": "Payments", "emoji": "💳", "themes": [
        "password reset friction", "failed transactions", "card verification",
        "refund delays", "payment method confusion", "two-factor auth",
    ]},
    {"name": "Onboarding", "emoji": "🚀", "themes": [
        "signup confusion", "email verification", "profile setup",
        "tutorial skip", "first value moment", "team invite flow",
    ]},
    {"name": "Search", "emoji": "🔍", "themes": [
        "empty results", "slow search", "filter usability",
        "relevance ranking", "autocomplete gaps", "saved searches",
    ]},
    {"name": "Checkout", "emoji": "🛒", "themes": [
        "checkout abandonment", "shipping estimate", "promo code errors",
        "guest checkout", "address validation", "mobile checkout",
    ]},
]

PARTICIPANTS = [
    {"name": "Alex Rivera", "title": "Product Manager", "email": "alex@acme.co"},
    {"name": "Jordan Lee", "title": "UX Designer", "email": "jordan@acme.co"},
    {"name": "Sam Patel", "title": "Engineer", "email": "sam@acme.co"},
    {"name": "Taylor Kim", "title": "Customer Success", "email": "taylor@acme.co"},
    {"name": "Morgan Chen", "title": "Small Business Owner", "email": "morgan@shop.io"},
    {"name": "Casey Brooks", "title": "Freelancer", "email": "casey@freelance.io"},
    {"name": "Riley Nguyen", "title": "Enterprise Admin", "email": "riley@corp.com"},
    {"name": "Jamie Ortiz", "title": "First-time User", "email": "jamie@gmail.com"},
    {"name": "Drew Walsh", "title": "Power User", "email": "drew@power.io"},
    {"name": "Quinn Adams", "title": "Support Agent", "email": "quinn@support.co"},
]

DIALOGUE_TEMPLATES = {
    "Payments": [
        ("Interviewer", "Walk me through the last time you tried to reset your password."),
        ("Participant", "I clicked forgot password but the email took almost ten minutes. I almost gave up and called support."),
        ("Interviewer", "What happened when you tried to pay after that?"),
        ("Participant", "The card verification failed twice even though my bank said the charge went through. Very confusing."),
        ("Interviewer", "How did refunds work?"),
        ("Participant", "Refund showed pending for five days. I had no idea when it would land."),
    ],
    "Onboarding": [
        ("Interviewer", "Tell me about your first day using the product."),
        ("Participant", "Signup was fine until email verification — I checked spam three times before it arrived."),
        ("Interviewer", "Did you complete the profile setup?"),
        ("Participant", "I skipped the tutorial because it felt too long. Then I couldn't find basic features."),
        ("Interviewer", "When did you feel the product was useful?"),
        ("Participant", "Only after a colleague invited me to a shared project. That was the first value moment."),
    ],
    "Search": [
        ("Interviewer", "How do you usually find past interviews or notes?"),
        ("Participant", "Search is slow and often returns empty results even when I know the quote exists."),
        ("Interviewer", "What about filters?"),
        ("Participant", "Filters are buried. Autocomplete rarely suggests the tag I actually use."),
        ("Interviewer", "Have you tried saved searches?"),
        ("Participant", "Didn't know that existed until someone on my team showed me last month."),
    ],
    "Checkout": [
        ("Interviewer", "Describe a recent purchase that didn't go smoothly."),
        ("Participant", "I abandoned checkout because shipping estimates never loaded on mobile."),
        ("Interviewer", "Did promo codes work?"),
        ("Participant", "My promo code errored with no explanation. Guest checkout saved me eventually."),
        ("Interviewer", "Anything else?"),
        ("Participant", "Address validation rejected my apartment number twice before it accepted."),
    ],
}

EXTRA_LINES = [
    "That's a recurring pain point across our user base.",
    "We hear that a lot from enterprise customers.",
    "Would a clearer error message have helped?",
    "Honestly, I expected it to just work.",
    "My team stopped using that flow entirely.",
    "It's better than it was six months ago, but still frustrating.",
]


def _uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _chunk_text(text: str, max_words: int = 80) -> list[str]:
    words = text.split()
    chunks = []
    for i in range(0, len(words), max_words - 20):
        chunk = " ".join(words[i : i + max_words])
        if chunk:
            chunks.append(chunk)
    return chunks or [text]


def seed_database() -> dict:
    init_db()
    media_url = str(MEDIA_PATH) if MEDIA_PATH.exists() else "https://example.com/mock-interview.mp4"
    stats = {"projects": 0, "transcripts": 0, "annotations": 0, "tags": 0}

    with get_session() as session:
        ws = Workspace(id=_uid("ws"), name="Acme Research", plan="team")
        session.add(ws)

        users = []
        for p in PARTICIPANTS:
            u = User(id=_uid("user"), name=p["name"], email=p["email"], title=p["title"])
            session.add(u)
            users.append(u)

        projects = []
        for i, spec in enumerate(PROJECTS):
            proj = Project(
                id=_uid("proj"),
                workspace_id=ws.id,
                name=spec["name"],
                emoji=spec["emoji"],
                session_count=0,
                created_on=datetime.utcnow() - timedelta(days=90 - i * 10),
            )
            session.add(proj)
            projects.append((proj, spec))
            stats["projects"] += 1

            for theme_name in spec["themes"]:
                tag = Tag(
                    id=_uid("tag"),
                    project_id=proj.id,
                    name=theme_name,
                    color=random.choice(["#6366f1", "#ec4899", "#14b8a6", "#f59e0b", "#ef4444"]),
                    description=f"Theme related to {theme_name} in {spec['name']}.",
                    created_on=datetime.utcnow() - timedelta(days=random.randint(10, 80)),
                )
                session.add(tag)
                stats["tags"] += 1

            session.add(
                Insight(
                    id=_uid("ins"),
                    project_id=proj.id,
                    text=f"Users consistently report friction around {spec['themes'][0]} in {spec['name']}.",
                )
            )

        session.flush()

        for proj, spec in projects:
            transcript_count = random.randint(7, 9)
            proj.session_count = transcript_count
            templates = DIALOGUE_TEMPLATES[spec["name"]]
            proj_tags = [t.name for t in session.query(Tag).filter(Tag.project_id == proj.id).all()]

            for t_idx in range(transcript_count):
                participant = random.choice(users)
                tid = _uid("tr")
                created = datetime.utcnow() - timedelta(days=random.randint(1, 85), hours=random.randint(0, 12))
                tr = Transcript(
                    id=tid,
                    project_id=proj.id,
                    file_name=f"{spec['name'].lower()}_{participant.name.replace(' ', '_').lower()}_{t_idx+1}.txt",
                    user_name=participant.name,
                    speaker_list="Interviewer,Participant",
                    media_url=media_url,
                    language="en",
                    created_on=created,
                )
                session.add(tr)
                stats["transcripts"] += 1

                ms = 0
                all_segments = []
                dialogue = list(templates)
                for _ in range(random.randint(1, 2)):
                    for line in random.sample(EXTRA_LINES, k=2):
                        dialogue.append(("Participant", line))

                for line_idx, (speaker, text) in enumerate(dialogue):
                    duration = 4000 + len(text) * 40
                    seg = TranscriptSegment(
                        id=_uid("seg"),
                        transcript_id=tid,
                        speaker=speaker,
                        text=text,
                        start_ms=ms,
                        end_ms=ms + duration,
                    )
                    session.add(seg)
                    all_segments.append(seg)
                    ms += duration + 500

                    if speaker == "Participant" and random.random() < 0.55:
                        tag = random.choice(proj_tags)
                        ann = Annotation(
                            id=_uid("ann"),
                            transcript_id=tid,
                            project_id=proj.id,
                            note_text=text,
                            from_ms=seg.start_ms,
                            to_ms=seg.end_ms,
                            tags=tag,
                            created_on=created + timedelta(minutes=line_idx),
                        )
                        session.add(ann)
                        stats["annotations"] += 1

                full_text = " ".join(s.text for s in all_segments)
                for ci, chunk in enumerate(_chunk_text(full_text)):
                    start = all_segments[min(ci, len(all_segments) - 1)].start_ms
                    end = all_segments[min(ci + 1, len(all_segments) - 1)].end_ms
                    session.add(
                        TranscriptChunk(
                            id=_uid("chk"),
                            transcript_id=tid,
                            text=chunk,
                            start_ms=start,
                            end_ms=end,
                            chunk_index=ci,
                        )
                    )

        rebuild_fts(session)

    return stats


def index_chroma() -> int:
    import chromadb
    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    ef = DefaultEmbeddingFunction()

    for name in ["transcript_chunks", "annotations"]:
        try:
            client.delete_collection(name)
        except Exception:
            pass

    chunks_col = client.get_or_create_collection("transcript_chunks", embedding_function=ef)
    quotes_col = client.get_or_create_collection("annotations", embedding_function=ef)

    ids, docs, metas = [], [], []
    with get_session() as session:
        for chunk in session.query(TranscriptChunk).all():
            tr = session.query(Transcript).filter(Transcript.id == chunk.transcript_id).first()
            ids.append(chunk.id)
            docs.append(chunk.text)
            metas.append(
                {
                    "transcript_id": chunk.transcript_id,
                    "project_id": tr.project_id if tr else "",
                    "start_ms": chunk.start_ms,
                    "end_ms": chunk.end_ms,
                    "entity_type": "chunk",
                }
            )
        if ids:
            chunks_col.add(ids=ids, documents=docs, metadatas=metas)

        ids, docs, metas = [], [], []
        for ann in session.query(Annotation).all():
            ids.append(ann.id)
            docs.append(ann.note_text)
            metas.append(
                {
                    "transcript_id": ann.transcript_id,
                    "project_id": ann.project_id,
                    "start_ms": ann.from_ms,
                    "end_ms": ann.to_ms,
                    "tags": ann.tags or "",
                    "entity_type": "annotation",
                }
            )
        if ids:
            quotes_col.add(ids=ids, documents=docs, metadatas=metas)

    return chunks_col.count() + quotes_col.count()


if __name__ == "__main__":
    print("Seeding SQLite database...")
    stats = seed_database()
    print(json.dumps(stats, indent=2))
    print("Indexing Chroma...")
    count = index_chroma()
    print(f"Indexed {count} vectors.")

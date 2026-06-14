"""Looppanel-shaped SQLAlchemy models (PoC subset)."""

from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    plan = Column(String, default="trial")
    created_on = Column(DateTime, default=datetime.utcnow)

    projects = relationship("Project", back_populates="workspace")


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True)
    workspace_id = Column(String, ForeignKey("workspaces.id"), nullable=False)
    name = Column(String, nullable=False)
    emoji = Column(String, default="📁")
    session_count = Column(Integer, default=0)
    created_on = Column(DateTime, default=datetime.utcnow)

    workspace = relationship("Workspace", back_populates="projects")
    transcripts = relationship("Transcript", back_populates="project")
    tags = relationship("Tag", back_populates="project")
    insights = relationship("Insight", back_populates="project")
    annotations = relationship("Annotation", back_populates="project")


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String)
    title = Column(String)
    created_on = Column(DateTime, default=datetime.utcnow)


class Transcript(Base):
    __tablename__ = "transcripts"

    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    file_name = Column(String)
    user_name = Column(String)
    speaker_list = Column(String)
    media_url = Column(String)
    language = Column(String, default="en")
    created_on = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="transcripts")
    segments = relationship("TranscriptSegment", back_populates="transcript")
    annotations = relationship("Annotation", back_populates="transcript")
    summaries = relationship("Summary", back_populates="transcript")
    chunks = relationship("TranscriptChunk", back_populates="transcript")


class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"

    id = Column(String, primary_key=True)
    transcript_id = Column(String, ForeignKey("transcripts.id"), nullable=False)
    speaker = Column(String)
    text = Column(Text, nullable=False)
    start_ms = Column(Integer, default=0)
    end_ms = Column(Integer, default=0)

    transcript = relationship("Transcript", back_populates="segments")


class TranscriptChunk(Base):
    __tablename__ = "transcript_chunks"

    id = Column(String, primary_key=True)
    transcript_id = Column(String, ForeignKey("transcripts.id"), nullable=False)
    text = Column(Text, nullable=False)
    start_ms = Column(Integer, default=0)
    end_ms = Column(Integer, default=0)
    chunk_index = Column(Integer, default=0)

    transcript = relationship("Transcript", back_populates="chunks")


class Annotation(Base):
    __tablename__ = "annotations"

    id = Column(String, primary_key=True)
    transcript_id = Column(String, ForeignKey("transcripts.id"), nullable=False)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    note_text = Column(Text, nullable=False)
    from_ms = Column(Integer, default=0)
    to_ms = Column(Integer, default=0)
    tags = Column(String)
    type = Column(String, default="quote")
    created_on = Column(DateTime, default=datetime.utcnow)

    transcript = relationship("Transcript", back_populates="annotations")
    project = relationship("Project", back_populates="annotations")


class Tag(Base):
    __tablename__ = "tags"

    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    name = Column(String, nullable=False)
    color = Column(String, default="#6366f1")
    description = Column(Text)
    type = Column(String, default="theme")
    created_on = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="tags")


class Insight(Base):
    __tablename__ = "insights"

    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    text = Column(Text, nullable=False)
    created_on = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="insights")


class Summary(Base):
    __tablename__ = "summaries"

    id = Column(String, primary_key=True)
    transcript_id = Column(String, ForeignKey("transcripts.id"))
    project_id = Column(String, ForeignKey("projects.id"))
    summary = Column(Text)
    summary_short = Column(Text)
    created_on = Column(DateTime, default=datetime.utcnow)

    transcript = relationship("Transcript", back_populates="summaries")


class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(String, primary_key=True)
    query = Column(String, nullable=False)
    ai_summary = Column(Text)
    filters = Column(Text)
    created_on = Column(DateTime, default=datetime.utcnow)

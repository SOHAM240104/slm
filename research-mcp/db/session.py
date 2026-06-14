"""Database session management."""

from contextlib import contextmanager

from sqlalchemy import event, text
from sqlalchemy.orm import Session, sessionmaker

from config import DATABASE_URL, DATA_DIR
from db.models import Base


def _make_engine():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
    engine = __import__("sqlalchemy").create_engine(DATABASE_URL, connect_args=connect_args)

    if DATABASE_URL.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_conn, _):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = _make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _init_fts(engine)


def _init_fts(eng) -> None:
    with eng.connect() as conn:
        conn.execute(
            text(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS search_fts USING fts5(
                    entity_type,
                    entity_id,
                    transcript_id,
                    project_id,
                    content,
                    tokenize='porter'
                )
                """
            )
        )
        conn.commit()


@contextmanager
def get_session():
    session: Session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

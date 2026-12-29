"""SQLAlchemy engine + session plumbing.

Synchronous engine on purpose: the ingestion / extraction / RAG pipelines are
CPU- and IO-heavy and run in worker processes, and FastAPI handles sync
dependencies on a threadpool just fine at this stage.
"""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.sqlalchemy_url,
    pool_pre_ping=True,
    # Fail fast when Postgres is down; without this a refused connection can hang for minutes on Windows.
    connect_args={"connect_timeout": 5},
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


class Base(DeclarativeBase):
    """Declarative base for every ORM model."""


def get_db() -> Iterator[Session]:
    """FastAPI dependency — yields a session, always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

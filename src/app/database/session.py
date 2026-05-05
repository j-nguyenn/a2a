"""Session lifecycle helpers for SQL repositories."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy.orm import Session, sessionmaker

from app.database.engine import get_db_engine


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Create and cache the shared session factory."""
    return sessionmaker(bind=get_db_engine(), class_=Session, autoflush=False, expire_on_commit=False)


@contextmanager
def get_session() -> Iterator[Session]:
    """Yield a session and guarantee closure after use."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
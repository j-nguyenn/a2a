"""Engine and schema initialization helpers."""

from __future__ import annotations

from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from app.database.config import get_database_settings
from app.workflow.data.sql.models import WorkflowSqlBase


def create_db_engine(connection_string: str | None = None) -> Engine:
    """Create a SQLAlchemy engine for the configured database."""
    resolved_connection_string = connection_string or get_database_settings().connection_string
    connect_args = {"check_same_thread": False} if resolved_connection_string.startswith("sqlite") else {}
    return create_engine(resolved_connection_string, future=True, connect_args=connect_args)


@lru_cache(maxsize=1)
def get_db_engine() -> Engine:
    """Return the shared SQLAlchemy engine instance."""
    return create_db_engine()


def initialize_database() -> None:
    """Create missing tables for local bootstrap scenarios."""
    WorkflowSqlBase.metadata.create_all(bind=get_db_engine())
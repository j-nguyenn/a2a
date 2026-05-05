"""Database settings resolution for the template runtime."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class DatabaseSettings:
    """Resolved database settings for the current runtime environment."""

    connection_string: str


@lru_cache(maxsize=1)
def get_database_settings() -> DatabaseSettings:
    """Resolve the database connection string from the environment."""
    connection_string = os.getenv("DATABASE_CONNECTION_STRING", "sqlite:///./local.db")
    return DatabaseSettings(connection_string=connection_string)
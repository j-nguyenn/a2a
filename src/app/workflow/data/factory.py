"""Default storage factory."""
from __future__ import annotations

from functools import lru_cache

from .protocol import WorkflowStorage
from .sql.storage import SqlWorkflowStorage


@lru_cache(maxsize=1)
def create_workflow_storage() -> WorkflowStorage:
    """Return the process-wide workflow storage implementation."""
    return SqlWorkflowStorage()

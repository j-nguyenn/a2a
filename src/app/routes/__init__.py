"""Route registration helpers."""
from __future__ import annotations

from .a2a import setup_a2a_agents
from .workflow import setup_workflow_api

__all__ = ["setup_a2a_agents", "setup_workflow_api"]

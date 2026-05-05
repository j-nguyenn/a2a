"""Workflow API request bodies."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class CreateWorkflowRequest(BaseModel):
    """Request body for creating a new workflow definition."""

    name: str = Field(..., min_length=1, max_length=255)


class ExecuteWorkflowRequest(BaseModel):
    """Request body for triggering a workflow execution."""

    payload: dict[str, Any] = Field(default_factory=dict)

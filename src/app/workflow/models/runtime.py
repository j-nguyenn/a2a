"""Runtime models passed between workflow executors and A2A agents."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class WorkflowRunState(BaseModel):
    """State object passed between workflow executors."""

    workflow_execution_id: UUID
    previous_stage: str | None = None


class AgentRequestPayload(BaseModel):
    """Payload sent from the workflow executor to the sample A2A agent."""

    input_text: str = Field(..., min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentResponsePayload(BaseModel):
    """Response payload emitted by the sample A2A agent."""

    processed_text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class WorkflowResultPayload(BaseModel):
    """Final workflow result returned by the template API."""

    summary: str
    metadata: dict[str, Any] = Field(default_factory=dict)
"""Response models exposed by the boilerplate workflow API."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.constants import WorkflowExecutionStatus


class ErrorDetail(BaseModel):
    """One field-level validation or error detail."""

    field: str = Field(..., description="Field or entity related to the error.")
    issue: str = Field(..., description="Description of the issue.")


class ErrorBody(BaseModel):
    """Structured error payload returned by the API."""

    code: str = Field(..., description="Stable machine-readable error code.")
    message: str = Field(..., description="Human-readable error description.")
    details: list[ErrorDetail | dict[str, str]] = Field(default_factory=list, description="Optional error details.")


class ErrorResponse(BaseModel):
    """Wrapper for API error responses."""

    error: ErrorBody


class WorkflowCreatedResponse(BaseModel):
    """Response returned when a workflow is created."""

    workflow_id: UUID
    created_at: datetime


class WorkflowStatusResponse(BaseModel):
    """Latest lifecycle state for a workflow execution."""

    workflow_id: UUID
    execution_id: UUID
    status: WorkflowExecutionStatus
    created_at: datetime
    updated_at: datetime


class WorkflowExecutionResultResponse(BaseModel):
    """Final stage payload returned by the workflow template."""

    workflow_id: UUID
    execution_id: UUID
    result: dict[str, Any]
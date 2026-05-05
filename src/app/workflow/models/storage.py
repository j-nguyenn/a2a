"""Pydantic records used by the workflow storage abstraction."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.constants import WorkflowExecutionResultSource, WorkflowExecutionStageUpdateStatus, WorkflowExecutionStatus


class WorkflowRecord(BaseModel):
    """Represents a persisted workflow row."""

    id: UUID = Field(..., description="Workflow row identifier.")
    created_at: datetime = Field(..., description="Workflow creation timestamp.")


class WorkflowExecutionRecord(BaseModel):
    """Represents one execution attempt under a workflow."""

    id: UUID = Field(..., description="Execution row identifier.")
    workflow_id: UUID = Field(..., description="Parent workflow row identifier.")
    status: WorkflowExecutionStatus = Field(..., description="Execution lifecycle status.")
    created_at: datetime = Field(..., description="Execution creation timestamp.")
    updated_at: datetime = Field(..., description="Last execution lifecycle change timestamp.")


class WorkflowExecutionStageRecord(BaseModel):
    """Represents one execution-scoped stage row."""

    id: UUID = Field(..., description="Stage row identifier.")
    workflow_execution_id: UUID = Field(..., description="Parent execution row identifier.")
    stage_name: str = Field(..., description="Workflow stage name.")
    status: WorkflowExecutionStageUpdateStatus = Field(..., description="Stage lifecycle status.")
    created_at: datetime = Field(..., description="Stage creation timestamp.")
    updated_at: datetime = Field(..., description="Last stage lifecycle change timestamp.")


class WorkflowExecutionResultRecord(BaseModel):
    """Represents one persisted stage output payload."""

    id: UUID = Field(..., description="Result row identifier.")
    workflow_execution_stage_id: UUID = Field(..., description="Owning stage row identifier.")
    revision: int = Field(..., description="Revision number for the stage output.")
    source: WorkflowExecutionResultSource = Field(..., description="Source that wrote the payload.")
    payload_json: dict[str, Any] = Field(..., description="Stored stage payload.")
    created_at: datetime = Field(..., description="Result creation timestamp.")
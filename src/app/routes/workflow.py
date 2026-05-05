"""Minimal workflow API routes backed by SQL storage and agent-framework executors."""

from __future__ import annotations

import asyncio
import os
from uuid import UUID

from fastapi import APIRouter, FastAPI, status

from app.core import conflict_error, not_found_error
from app.models import (
    CreateWorkflowRequest,
    ExecuteWorkflowRequest,
    WorkflowCreatedResponse,
    WorkflowExecutionResultResponse,
    WorkflowStatusResponse,
)
from app.models.constants import WorkflowExecutionStages
from app.workflow.data.factory import create_workflow_storage
from app.workflow.data.protocol import WorkflowStorage
from app.workflow.models.errors import WorkflowExecutionConflictError
from app.workflow.models.runtime import WorkflowRunState
from app.workflow.runner import WorkflowRunner

workflow_storage: WorkflowStorage = create_workflow_storage()
router = APIRouter(prefix="/api/workflows", tags=["Workflow"])

DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_SAMPLE_AGENT_A2A_ENDPOINT = f"{os.getenv('API_BASE_URL', DEFAULT_API_BASE_URL).rstrip('/')}/a2a/sample_agent"


def _get_a2a_timeout_seconds() -> float:
    """Read and validate the shared A2A client timeout."""
    raw_timeout = os.getenv("A2A_TIMEOUT_SECONDS", "30")
    try:
        timeout_seconds = float(raw_timeout)
    except ValueError as exc:
        raise ValueError("Invalid A2A_TIMEOUT_SECONDS value") from exc

    if timeout_seconds <= 0:
        raise ValueError("Invalid A2A_TIMEOUT_SECONDS value")

    return timeout_seconds


@router.post("", response_model=WorkflowCreatedResponse, status_code=status.HTTP_201_CREATED)
def create_workflow(request: CreateWorkflowRequest) -> WorkflowCreatedResponse:
    """Persist a workflow definition that can be executed later."""
    workflow_record = workflow_storage.create_workflow(input_payload=request.model_dump(mode="json"))
    return WorkflowCreatedResponse(workflow_id=workflow_record.id, created_at=workflow_record.created_at)


@router.post("/{workflow_id}/execute", response_model=WorkflowStatusResponse, status_code=status.HTTP_202_ACCEPTED)
async def execute_workflow(workflow_id: UUID, request: ExecuteWorkflowRequest) -> WorkflowStatusResponse:
    """Start a new workflow execution when no active run exists."""
    if not workflow_storage.workflow_exists(workflow_id):
        raise not_found_error("Workflow", str(workflow_id))

    if workflow_storage.is_workflow_execution_in_progress(workflow_id):
        raise conflict_error("Workflow is already running. Wait for completion before triggering again.")

    try:
        workflow_execution = workflow_storage.create_workflow_execution(workflow_id=workflow_id, search_tags=request.search_tags)
    except WorkflowExecutionConflictError as exc:
        raise conflict_error("Workflow is already running. Wait for completion before triggering again.") from exc

    workflow_storage.create_workflow_execution_stages(execution_id=workflow_execution.id)

    workflow_runner = WorkflowRunner(
        workflow_storage=workflow_storage,
        sample_agent_a2a_endpoint=os.getenv("SAMPLE_AGENT_A2A_ENDPOINT", DEFAULT_SAMPLE_AGENT_A2A_ENDPOINT),
        a2a_timeout_seconds=_get_a2a_timeout_seconds(),
    )
    asyncio.get_running_loop().create_task(workflow_runner.run(WorkflowRunState(workflow_execution_id=workflow_execution.id)))

    return WorkflowStatusResponse(
        workflow_id=workflow_id,
        execution_id=workflow_execution.id,
        status=workflow_execution.status,
        created_at=workflow_execution.created_at,
        updated_at=workflow_execution.updated_at,
    )


@router.get("/{workflow_id}", response_model=WorkflowStatusResponse)
def get_workflow_status(workflow_id: UUID) -> WorkflowStatusResponse:
    """Return the latest execution status for a workflow."""
    if not workflow_storage.workflow_exists(workflow_id):
        raise not_found_error("Workflow", str(workflow_id))

    workflow_execution = workflow_storage.get_latest_workflow_execution(workflow_id)
    if workflow_execution is None:
        raise not_found_error("WorkflowExecution", str(workflow_id))

    return WorkflowStatusResponse(
        workflow_id=workflow_id,
        execution_id=workflow_execution.id,
        status=workflow_execution.status,
        created_at=workflow_execution.created_at,
        updated_at=workflow_execution.updated_at,
    )


@router.get("/{workflow_id}/result", response_model=WorkflowExecutionResultResponse)
def get_workflow_result(workflow_id: UUID) -> WorkflowExecutionResultResponse:
    """Return the latest finalized workflow payload when available."""
    if not workflow_storage.workflow_exists(workflow_id):
        raise not_found_error("Workflow", str(workflow_id))

    workflow_execution = workflow_storage.get_latest_workflow_execution(workflow_id)
    if workflow_execution is None:
        raise not_found_error("WorkflowExecution", str(workflow_id))

    result = workflow_storage.get_workflow_execution_result_by_stage_name(workflow_execution.id, WorkflowExecutionStages.FINALIZE.value)
    if result is None:
        raise not_found_error("WorkflowResult", str(workflow_execution.id))

    return WorkflowExecutionResultResponse(
        workflow_id=workflow_id,
        execution_id=workflow_execution.id,
        result=result.payload_json,
    )


def setup_workflow_api(app: FastAPI) -> None:
    """Register workflow endpoints on the FastAPI application."""
    app.include_router(router)
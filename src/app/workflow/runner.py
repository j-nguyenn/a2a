"""Minimal workflow orchestrator built on agent-framework."""

from __future__ import annotations

import logging
from uuid import UUID

from agent_framework import Workflow, WorkflowBuilder, WorkflowEvent

from app.models.constants import (
    EXECUTOR_EVENT_TO_STAGE_STATUS,
    EXECUTOR_EVENT_TYPES,
    WORKFLOW_EVENT_TO_EXECUTION_STATUS,
    WORKFLOW_EVENT_TYPES,
    ExecutorEventTypes,
    WorkflowEventTypes,
    WorkflowExecutionStages,
    WorkflowExecutionStatus,
)
from app.workflow.data.protocol import WorkflowStorage
from app.workflow.executors.agent_stage import SampleAgentStageExecutor
from app.workflow.executors.finalize import FinalizeExecutor
from app.workflow.executors.start import WorkflowStartExecutor
from app.workflow.models.runtime import WorkflowRunState

logger = logging.getLogger(__name__)


class WorkflowRunner:
    """Coordinates workflow construction, execution, and persistence updates."""

    def __init__(self, workflow_storage: WorkflowStorage, sample_agent_a2a_endpoint: str, a2a_timeout_seconds: float) -> None:
        self._workflow_storage = workflow_storage
        self._workflow_start_executor = WorkflowStartExecutor(
            executor_id=WorkflowExecutionStages.WORKFLOW_START,
            workflow_storage=workflow_storage,
        )
        self._sample_agent_executor = SampleAgentStageExecutor(
            executor_id=WorkflowExecutionStages.SAMPLE_AGENT,
            workflow_storage=workflow_storage,
            a2a_endpoint=sample_agent_a2a_endpoint,
            timeout_seconds=a2a_timeout_seconds,
        )
        self._finalize_executor = FinalizeExecutor(
            executor_id=WorkflowExecutionStages.FINALIZE,
            workflow_storage=workflow_storage,
        )

    def build_workflow(self) -> Workflow:
        """Build the fixed three-stage workflow graph."""
        return (
            WorkflowBuilder(start_executor=self._workflow_start_executor, output_executors=[self._finalize_executor])
            .add_edge(self._workflow_start_executor, self._sample_agent_executor)
            .add_edge(self._sample_agent_executor, self._finalize_executor)
            .build()
        )

    async def run(self, workflow_run_state: WorkflowRunState) -> None:
        """Execute the workflow and update persisted lifecycle state."""
        workflow_execution_id = workflow_run_state.workflow_execution_id
        try:
            workflow = self.build_workflow()
            async for event in workflow.run(workflow_run_state, stream=True):
                await self.handle_workflow_event(workflow_execution_id, event)
                if getattr(event, "type", None) == WorkflowEventTypes.FAILED.value:
                    return

            self._workflow_storage.update_workflow_execution_status(workflow_execution_id, WorkflowExecutionStatus.COMPLETED)
        except Exception:
            self._workflow_storage.update_workflow_execution_status(workflow_execution_id, WorkflowExecutionStatus.FAILED)
            logger.exception("Workflow execution failed", extra={"workflow_execution_id": str(workflow_execution_id)})

    async def handle_workflow_event(self, workflow_execution_id: UUID, workflow_event: WorkflowEvent) -> None:
        """Update storage in response to workflow and executor events."""
        if workflow_event.type in EXECUTOR_EVENT_TYPES:
            await self.handle_stage_update_event(workflow_execution_id, workflow_event)
        elif workflow_event.type in WORKFLOW_EVENT_TYPES:
            await self.handle_workflow_update_event(workflow_execution_id, workflow_event)

    async def handle_stage_update_event(self, workflow_execution_id: UUID, workflow_event: WorkflowEvent) -> None:
        """Update persisted stage state from executor events."""
        event_type = ExecutorEventTypes(workflow_event.type)
        stage_name = workflow_event.executor_id
        if stage_name is None:
            raise ValueError(f"Missing executor_id in workflow event: {workflow_event}")

        self._workflow_storage.update_workflow_execution_stage(
            workflow_execution_id=workflow_execution_id,
            workflow_execution_stage_name=stage_name,
            status=EXECUTOR_EVENT_TO_STAGE_STATUS[event_type],
        )

    async def handle_workflow_update_event(self, workflow_execution_id: UUID, workflow_event: WorkflowEvent) -> None:
        """Update persisted execution state from workflow events."""
        event_type = WorkflowEventTypes(workflow_event.type)
        self._workflow_storage.update_workflow_execution_status(
            workflow_execution_id=workflow_execution_id,
            status=WORKFLOW_EVENT_TO_EXECUTION_STATUS[event_type],
        )
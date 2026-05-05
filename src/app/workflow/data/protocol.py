"""Protocol definitions for workflow persistence."""

from __future__ import annotations

from typing import Any, Protocol
from uuid import UUID

from app.models.constants import WorkflowExecutionResultSource, WorkflowExecutionStageUpdateStatus, WorkflowExecutionStatus
from app.workflow.models.storage import WorkflowExecutionRecord, WorkflowExecutionResultRecord, WorkflowExecutionStageRecord, WorkflowRecord


class WorkflowStorage(Protocol):
    """Abstraction for workflow persistence to allow alternate implementations."""

    def create_workflow(self, input_payload: dict[str, Any]) -> WorkflowRecord:
        """Persist a workflow definition and return the stored record."""
        raise NotImplementedError

    def workflow_exists(self, workflow_id: UUID) -> bool:
        """Return whether the workflow exists."""
        raise NotImplementedError

    def get_latest_workflow_execution(self, workflow_id: UUID) -> WorkflowExecutionRecord | None:
        """Return the newest execution for the supplied workflow."""
        raise NotImplementedError

    def get_workflow_input_by_execution_id(self, execution_id: UUID) -> dict[str, Any] | None:
        """Load the persisted workflow input attached to an execution."""
        raise NotImplementedError

    def is_workflow_execution_in_progress(self, workflow_id: UUID) -> bool:
        """Return whether the workflow already has an active execution."""
        raise NotImplementedError

    def create_workflow_execution(
        self,
        workflow_id: UUID,
        search_tags: dict[str, Any],
        status: WorkflowExecutionStatus = WorkflowExecutionStatus.RUNNING,
    ) -> WorkflowExecutionRecord:
        """Create a single execution for the workflow."""
        raise NotImplementedError

    def create_workflow_execution_stages(self, execution_id: UUID) -> list[WorkflowExecutionStageRecord]:
        """Create the fixed stage rows for a newly created execution."""
        raise NotImplementedError

    def create_workflow_execution_result(
        self,
        workflow_execution_id: UUID,
        workflow_execution_stage_name: str,
        source: WorkflowExecutionResultSource,
        payload_json: dict[str, Any],
    ) -> WorkflowExecutionResultRecord:
        """Persist a new stage result revision."""
        raise NotImplementedError

    def get_workflow_execution_result_by_stage_name(self, execution_id: UUID, stage_name: str) -> WorkflowExecutionResultRecord | None:
        """Return the latest persisted result for a stage within one execution."""
        raise NotImplementedError

    def update_workflow_execution_stage(
        self,
        workflow_execution_id: UUID,
        workflow_execution_stage_name: str,
        status: WorkflowExecutionStageUpdateStatus,
    ) -> WorkflowExecutionStageRecord:
        """Update the status of an execution stage."""
        raise NotImplementedError

    def update_workflow_execution_status(self, workflow_execution_id: UUID, status: WorkflowExecutionStatus) -> WorkflowExecutionRecord:
        """Update the lifecycle status of an execution."""
        raise NotImplementedError
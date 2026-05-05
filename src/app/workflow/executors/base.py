"""Shared base class for workflow executors."""

from __future__ import annotations

from abc import ABC
from typing import Any, TypeVar
from uuid import UUID

from agent_framework import Executor
from pydantic import BaseModel

from app.models.constants import WorkflowExecutionResultSource
from app.workflow.data.protocol import WorkflowStorage

ResultModelT = TypeVar("ResultModelT", bound=BaseModel)


class WorkflowExecutorBase(Executor, ABC):
    """Base executor that exposes result persistence helpers."""

    def __init__(self, executor_id: str, workflow_storage: WorkflowStorage) -> None:
        super().__init__(id=executor_id)
        self._workflow_storage = workflow_storage

    def _store_workflow_result(
        self,
        workflow_execution_id: UUID,
        result_payload: BaseModel | dict[str, Any],
        source: WorkflowExecutionResultSource = WorkflowExecutionResultSource.WORKFLOW,
        workflow_execution_stage_name: str | None = None,
    ) -> None:
        """Persist a result payload for the current or supplied stage."""
        payload_json = result_payload.model_dump(mode="json") if isinstance(result_payload, BaseModel) else result_payload
        self._workflow_storage.create_workflow_execution_result(
            workflow_execution_id=workflow_execution_id,
            workflow_execution_stage_name=workflow_execution_stage_name or self.id,
            source=source,
            payload_json=payload_json,
        )

    def _get_workflow_result(self, workflow_execution_id: UUID, result_type: type[ResultModelT], workflow_execution_stage_name: str) -> ResultModelT | None:
        """Load the latest stored stage result and validate it as the supplied model."""
        stored_result = self._workflow_storage.get_workflow_execution_result_by_stage_name(workflow_execution_id, workflow_execution_stage_name)
        if stored_result is None:
            return None
        return result_type.model_validate(stored_result.payload_json)
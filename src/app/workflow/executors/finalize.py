"""Output executor that builds the final workflow result payload."""

from __future__ import annotations

from agent_framework import WorkflowContext, handler

from app.models.constants import WorkflowExecutionStages
from app.workflow.data.protocol import WorkflowStorage
from app.workflow.executors.base import WorkflowExecutorBase
from app.workflow.models.runtime import AgentResponsePayload, WorkflowResultPayload, WorkflowRunState


class FinalizeExecutor(WorkflowExecutorBase):
    """Read the upstream A2A result and persist a final workflow payload."""

    def __init__(self, executor_id: str, workflow_storage: WorkflowStorage) -> None:
        super().__init__(executor_id=executor_id, workflow_storage=workflow_storage)

    @handler()
    async def finalize(self, workflow_run_state: WorkflowRunState, context: WorkflowContext[WorkflowRunState]) -> None:
        """Persist the final payload for the workflow execution."""
        del context
        agent_result = self._get_workflow_result(
            workflow_execution_id=workflow_run_state.workflow_execution_id,
            result_type=AgentResponsePayload,
            workflow_execution_stage_name=WorkflowExecutionStages.SAMPLE_AGENT.value,
        )
        if agent_result is None:
            raise ValueError("Sample agent result not found")

        self._store_workflow_result(
            workflow_execution_id=workflow_run_state.workflow_execution_id,
            result_payload=WorkflowResultPayload(
                summary=agent_result.processed_text,
                metadata=agent_result.metadata,
            ),
        )
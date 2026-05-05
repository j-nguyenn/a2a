"""Initial workflow executor that forwards the runtime state."""

from __future__ import annotations

from agent_framework import WorkflowContext, handler

from app.workflow.data.protocol import WorkflowStorage
from app.workflow.executors.base import WorkflowExecutorBase
from app.workflow.models.runtime import WorkflowRunState


class WorkflowStartExecutor(WorkflowExecutorBase):
    """Pass through the incoming state to start downstream stages."""

    def __init__(self, executor_id: str, workflow_storage: WorkflowStorage) -> None:
        super().__init__(executor_id=executor_id, workflow_storage=workflow_storage)

    @handler()
    async def start(self, workflow_run_state: WorkflowRunState, context: WorkflowContext[WorkflowRunState]) -> None:
        """Send the initial workflow state to the next stage."""
        await context.send_message(workflow_run_state)
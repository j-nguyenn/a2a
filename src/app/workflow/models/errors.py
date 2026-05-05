"""Workflow execution errors."""
from __future__ import annotations


class WorkflowExecutionConflictError(Exception):
    """Raised when a workflow already has an active execution."""

    def __init__(self, workflow_id: str, execution_id: str) -> None:
        super().__init__(
            f"Workflow '{workflow_id}' already has an active execution '{execution_id}'."
        )
        self.workflow_id = workflow_id
        self.execution_id = execution_id

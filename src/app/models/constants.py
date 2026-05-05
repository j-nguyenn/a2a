"""Workflow lifecycle constants used by storage and orchestration."""

from enum import StrEnum


class WorkflowExecutionStageUpdateStatus(StrEnum):
    """Allowed statuses for stage rows."""

    PENDING = "pending"
    STARTED = "started"
    COMPLETE = "complete"
    FAILED = "failed"


class WorkflowExecutionStatus(StrEnum):
    """Allowed lifecycle statuses for execution rows."""

    ACCEPTED = "accepted"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class WorkflowExecutionResultSource(StrEnum):
    """Allowed sources for persisted stage results."""

    WORKFLOW = "workflow"
    API = "api"


class WorkflowEventTypes(StrEnum):
    """Workflow-level event names emitted by the agent framework."""

    STARTED = "started"
    FAILED = "failed"


class ExecutorEventTypes(StrEnum):
    """Executor-level event names emitted by the agent framework."""

    INVOKED = "executor_invoked"
    COMPLETED = "executor_completed"
    FAILED = "executor_failed"


WORKFLOW_EVENT_TYPES = {event_type.value for event_type in WorkflowEventTypes}
EXECUTOR_EVENT_TYPES = {event_type.value for event_type in ExecutorEventTypes}

WORKFLOW_EVENT_TO_EXECUTION_STATUS: dict[WorkflowEventTypes, WorkflowExecutionStatus] = {
    WorkflowEventTypes.STARTED: WorkflowExecutionStatus.RUNNING,
    WorkflowEventTypes.FAILED: WorkflowExecutionStatus.FAILED,
}

EXECUTOR_EVENT_TO_STAGE_STATUS: dict[ExecutorEventTypes, WorkflowExecutionStageUpdateStatus] = {
    ExecutorEventTypes.INVOKED: WorkflowExecutionStageUpdateStatus.STARTED,
    ExecutorEventTypes.COMPLETED: WorkflowExecutionStageUpdateStatus.COMPLETE,
    ExecutorEventTypes.FAILED: WorkflowExecutionStageUpdateStatus.FAILED,
}


class WorkflowExecutionStages(StrEnum):
    """Fixed stage names created for each execution."""

    WORKFLOW_START = "workflow_start"
    SAMPLE_AGENT = "sample_agent"
    FINALIZE = "finalize"
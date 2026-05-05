"""SQLAlchemy implementation of the workflow storage protocol."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from threading import Lock
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.session import get_session_factory
from app.models.constants import WorkflowExecutionResultSource, WorkflowExecutionStages, WorkflowExecutionStageUpdateStatus, WorkflowExecutionStatus
from app.workflow.data.protocol import WorkflowStorage
from app.workflow.data.sql.models import Workflow, WorkflowExecution, WorkflowExecutionResult, WorkflowExecutionStage
from app.workflow.models.errors import WorkflowExecutionConflictError
from app.workflow.models.storage import WorkflowExecutionRecord, WorkflowExecutionResultRecord, WorkflowExecutionStageRecord, WorkflowRecord


class SqlWorkflowStorage(WorkflowStorage):
    """SQL-backed workflow repository used by the template."""

    _workflow_creation_locks: dict[UUID, Lock] = {}
    _workflow_creation_locks_guard = Lock()

    def __init__(self, session_factory: Callable[[], Session] | None = None) -> None:
        self._session_factory = session_factory or get_session_factory()

    @classmethod
    def _get_or_create_workflow_lock(cls, workflow_id: UUID) -> Lock:
        """Return a shared lock used to serialize execution creation per workflow."""
        with cls._workflow_creation_locks_guard:
            lock = cls._workflow_creation_locks.get(workflow_id)
            if lock is None:
                lock = Lock()
                cls._workflow_creation_locks[workflow_id] = lock
            return lock

    @staticmethod
    def _now() -> datetime:
        """Return the current UTC time."""
        return datetime.now(UTC)

    @contextmanager
    def _session_scope(self) -> Iterator[Session]:
        """Yield a session and always close it after use."""
        session = self._session_factory()
        try:
            yield session
        finally:
            session.close()

    @staticmethod
    def _to_workflow_record(row: Workflow) -> WorkflowRecord:
        """Map an ORM workflow row to its Pydantic record model."""
        return WorkflowRecord(id=row.id, created_at=row.created_at)

    @staticmethod
    def _to_execution_record(row: WorkflowExecution) -> WorkflowExecutionRecord:
        """Map an ORM execution row to its Pydantic record model."""
        return WorkflowExecutionRecord(
            id=row.id,
            workflow_id=row.workflow_id,
            status=WorkflowExecutionStatus(row.status),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    @staticmethod
    def _to_stage_record(row: WorkflowExecutionStage) -> WorkflowExecutionStageRecord:
        """Map an ORM stage row to its Pydantic record model."""
        return WorkflowExecutionStageRecord(
            id=row.id,
            workflow_execution_id=row.workflow_execution_id,
            stage_name=row.stage_name,
            status=WorkflowExecutionStageUpdateStatus(row.status),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    @staticmethod
    def _to_result_record(row: WorkflowExecutionResult) -> WorkflowExecutionResultRecord:
        """Map an ORM result row to its Pydantic record model."""
        return WorkflowExecutionResultRecord(
            id=row.id,
            workflow_execution_stage_id=row.workflow_execution_stage_id,
            revision=row.revision,
            source=WorkflowExecutionResultSource(row.source),
            payload_json=row.payload_json,
            created_at=row.created_at,
        )

    def create_workflow(self, input_payload: dict[str, Any]) -> WorkflowRecord:
        """Create and persist a workflow row."""
        with self._session_scope() as session:
            workflow = Workflow(created_at=self._now(), input_payload_json=input_payload)
            session.add(workflow)
            session.commit()
            session.refresh(workflow)
            return self._to_workflow_record(workflow)

    def workflow_exists(self, workflow_id: UUID) -> bool:
        """Return whether a workflow exists for the supplied id."""
        with self._session_scope() as session:
            stmt = select(Workflow.id).where(Workflow.id == workflow_id).limit(1)
            return session.execute(stmt).scalar_one_or_none() is not None

    def get_latest_workflow_execution(self, workflow_id: UUID) -> WorkflowExecutionRecord | None:
        """Return the newest execution for the workflow or None when absent."""
        with self._session_scope() as session:
            stmt = select(WorkflowExecution).where(WorkflowExecution.workflow_id == workflow_id).order_by(WorkflowExecution.created_at.desc()).limit(1)
            execution = session.execute(stmt).scalar_one_or_none()
            if execution is None:
                return None
            return self._to_execution_record(execution)

    def get_workflow_input_by_execution_id(self, execution_id: UUID) -> dict[str, Any] | None:
        """Return persisted workflow input for the supplied execution id."""
        with self._session_scope() as session:
            stmt = select(Workflow.input_payload_json).join(WorkflowExecution, WorkflowExecution.workflow_id == Workflow.id).where(WorkflowExecution.id == execution_id).limit(1)
            input_payload = session.execute(stmt).scalar_one_or_none()
            if not isinstance(input_payload, dict):
                return None
            return input_payload

    def is_workflow_execution_in_progress(self, workflow_id: UUID) -> bool:
        """Return whether an accepted or running execution already exists."""
        with self._session_scope() as session:
            stmt = (
                select(WorkflowExecution.id)
                .where(WorkflowExecution.workflow_id == workflow_id)
                .where(WorkflowExecution.status.in_([WorkflowExecutionStatus.ACCEPTED.value, WorkflowExecutionStatus.RUNNING.value]))
                .limit(1)
            )
            return session.execute(stmt).scalar_one_or_none() is not None

    def create_workflow_execution(
        self,
        workflow_id: UUID,
        search_tags: dict[str, Any],
        status: WorkflowExecutionStatus = WorkflowExecutionStatus.RUNNING,
    ) -> WorkflowExecutionRecord:
        """Create one execution when no other active execution exists."""
        workflow_lock = self._get_or_create_workflow_lock(workflow_id)
        with workflow_lock:
            with self._session_scope() as session:
                in_progress_stmt = (
                    select(WorkflowExecution.id)
                    .where(WorkflowExecution.workflow_id == workflow_id)
                    .where(WorkflowExecution.status.in_([WorkflowExecutionStatus.ACCEPTED.value, WorkflowExecutionStatus.RUNNING.value]))
                    .limit(1)
                )
                if session.execute(in_progress_stmt).scalar_one_or_none() is not None:
                    raise WorkflowExecutionConflictError("Workflow is already running. Wait for completion before triggering again.")

                now = self._now()
                execution = WorkflowExecution(
                    workflow_id=workflow_id,
                    status=status.value,
                    search_tags_json=search_tags,
                    created_at=now,
                    updated_at=now,
                )
                session.add(execution)
                session.commit()
                session.refresh(execution)
                return self._to_execution_record(execution)

    def create_workflow_execution_stages(self, execution_id: UUID) -> list[WorkflowExecutionStageRecord]:
        """Create fixed stage rows for a newly created execution."""
        with self._session_scope() as session:
            now = self._now()
            stage_rows = [
                WorkflowExecutionStage(
                    workflow_execution_id=execution_id,
                    stage_name=stage.value,
                    status=WorkflowExecutionStageUpdateStatus.PENDING.value,
                    created_at=now,
                    updated_at=now,
                )
                for stage in WorkflowExecutionStages
            ]
            session.add_all(stage_rows)
            session.commit()
            for stage_row in stage_rows:
                session.refresh(stage_row)
            return [self._to_stage_record(stage_row) for stage_row in stage_rows]

    def create_workflow_execution_result(
        self,
        workflow_execution_id: UUID,
        workflow_execution_stage_name: str,
        source: WorkflowExecutionResultSource,
        payload_json: dict[str, Any],
    ) -> WorkflowExecutionResultRecord:
        """Persist a new revisioned result row for the supplied stage."""
        with self._session_scope() as session:
            stage_stmt = (
                select(WorkflowExecutionStage)
                .where(WorkflowExecutionStage.workflow_execution_id == workflow_execution_id)
                .where(WorkflowExecutionStage.stage_name == workflow_execution_stage_name)
                .limit(1)
            )
            stage = session.execute(stage_stmt).scalar_one_or_none()
            if stage is None:
                raise ValueError(f"Stage {workflow_execution_stage_name} not found for execution {workflow_execution_id}")

            revision_stmt = select(func.max(WorkflowExecutionResult.revision)).where(WorkflowExecutionResult.workflow_execution_stage_id == stage.id)
            max_revision = session.execute(revision_stmt).scalar_one_or_none()
            next_revision = (max_revision or 0) + 1

            result = WorkflowExecutionResult(
                workflow_execution_stage_id=stage.id,
                revision=next_revision,
                source=source.value,
                payload_json=payload_json,
                created_at=self._now(),
            )
            session.add(result)
            session.commit()
            session.refresh(result)
            return self._to_result_record(result)

    def get_workflow_execution_result_by_stage_name(self, execution_id: UUID, stage_name: str) -> WorkflowExecutionResultRecord | None:
        """Return the newest result row for the supplied stage within one execution."""
        with self._session_scope() as session:
            stage_stmt = select(WorkflowExecutionStage).where(WorkflowExecutionStage.workflow_execution_id == execution_id).where(WorkflowExecutionStage.stage_name == stage_name).limit(1)
            stage = session.execute(stage_stmt).scalar_one_or_none()
            if stage is None:
                return None

            result_stmt = select(WorkflowExecutionResult).where(WorkflowExecutionResult.workflow_execution_stage_id == stage.id).order_by(WorkflowExecutionResult.revision.desc()).limit(1)
            result = session.execute(result_stmt).scalar_one_or_none()
            if result is None:
                return None
            return self._to_result_record(result)

    def update_workflow_execution_stage(
        self,
        workflow_execution_id: UUID,
        workflow_execution_stage_name: str,
        status: WorkflowExecutionStageUpdateStatus,
    ) -> WorkflowExecutionStageRecord:
        """Update the status of one stage within an execution."""
        with self._session_scope() as session:
            stmt = (
                select(WorkflowExecutionStage)
                .where(WorkflowExecutionStage.workflow_execution_id == workflow_execution_id)
                .where(WorkflowExecutionStage.stage_name == workflow_execution_stage_name)
                .limit(1)
            )
            stage = session.execute(stmt).scalar_one_or_none()
            if stage is None:
                raise ValueError(f"Stage {workflow_execution_stage_name} not found for execution {workflow_execution_id}")

            stage.status = status.value
            stage.updated_at = self._now()
            session.commit()
            session.refresh(stage)
            return self._to_stage_record(stage)

    def update_workflow_execution_status(self, workflow_execution_id: UUID, status: WorkflowExecutionStatus) -> WorkflowExecutionRecord:
        """Update the lifecycle status of the supplied execution."""
        with self._session_scope() as session:
            stmt = select(WorkflowExecution).where(WorkflowExecution.id == workflow_execution_id).limit(1)
            execution = session.execute(stmt).scalar_one_or_none()
            if execution is None:
                raise ValueError(f"Execution {workflow_execution_id} not found")

            execution.status = status.value
            execution.updated_at = self._now()
            session.commit()
            session.refresh(execution)
            return self._to_execution_record(execution)
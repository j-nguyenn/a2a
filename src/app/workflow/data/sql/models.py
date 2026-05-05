"""SQLAlchemy ORM models for workflow persistence."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class WorkflowSqlBase(DeclarativeBase):
    """Declarative base for the template workflow tables."""


class Workflow(WorkflowSqlBase):
    """Workflow root entity storing user input for future executions."""

    __tablename__ = "workflow"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    input_payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class WorkflowExecution(WorkflowSqlBase):
    """Workflow execution lifecycle entity."""

    __tablename__ = "workflow_execution"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workflow_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("workflow.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    search_tags_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))

    __table_args__ = (
        Index("ix_workflow_execution_workflow_id", "workflow_id"),
        Index("ix_workflow_execution_workflow_status", "workflow_id", "status"),
        Index("ix_workflow_execution_workflow_created_at", "workflow_id", "created_at"),
    )


class WorkflowExecutionStage(WorkflowSqlBase):
    """Execution-scoped stage status row."""

    __tablename__ = "workflow_execution_stage"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workflow_execution_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("workflow_execution.id", ondelete="CASCADE"), nullable=False)
    stage_name: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))

    __table_args__ = (
        UniqueConstraint("workflow_execution_id", "stage_name", name="uq_workflow_execution_stage_name"),
        Index("ix_workflow_execution_stage_execution", "workflow_execution_id"),
    )


class WorkflowExecutionResult(WorkflowSqlBase):
    """Revisioned payload row owned by one execution stage."""

    __tablename__ = "workflow_execution_result"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workflow_execution_stage_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("workflow_execution_stage.id", ondelete="CASCADE"), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))

    __table_args__ = (
        UniqueConstraint("workflow_execution_stage_id", "revision", name="uq_workflow_execution_result_stage_revision"),
        Index("ix_workflow_execution_result_stage", "workflow_execution_stage_id"),
    )
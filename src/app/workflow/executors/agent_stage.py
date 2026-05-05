"""Workflow executor that invokes the sample A2A agent."""

from __future__ import annotations

from collections.abc import AsyncIterator

from a2a.client import ClientEvent
from a2a.types import DataPart, Message, Part, Role
from agent_framework import WorkflowContext, handler

from app.models.requests import CreateWorkflowRequest
from app.workflow.data.protocol import WorkflowStorage
from app.workflow.executors.a2a_base import A2AExecutorBase
from app.workflow.models.runtime import AgentRequestPayload, AgentResponsePayload, WorkflowRunState
from app.workflow.utility.a2a_response_parser import parse_single_data_response


class SampleAgentStageExecutor(A2AExecutorBase[AgentRequestPayload, AgentResponsePayload]):
    """Build a sample agent request from workflow input and persist the response."""

    def __init__(self, executor_id: str, workflow_storage: WorkflowStorage, a2a_endpoint: str, timeout_seconds: float) -> None:
        super().__init__(executor_id=executor_id, workflow_storage=workflow_storage, a2a_endpoint=a2a_endpoint, timeout_seconds=timeout_seconds)

    async def parse_response(self, response: AsyncIterator[ClientEvent | Message]) -> AgentResponsePayload:
        """Parse a single A2A response payload into the expected Pydantic model."""
        return await parse_single_data_response(response, AgentResponsePayload)

    def build_message(self, payload: AgentRequestPayload) -> Message:
        """Serialize the request payload as an A2A data message."""
        return Message(role=Role.user, parts=[Part(DataPart(data=payload.model_dump(mode="json")))], message_id="sample-agent-request")

    def _get_workflow_request(self, workflow_execution_id) -> CreateWorkflowRequest:
        """Load the persisted workflow input for the supplied execution."""
        workflow_input = self._workflow_storage.get_workflow_input_by_execution_id(workflow_execution_id)
        if workflow_input is None:
            raise ValueError(f"Workflow input not found for execution {workflow_execution_id}")
        return CreateWorkflowRequest.model_validate(workflow_input)

    @handler()
    async def execute(self, workflow_run_state: WorkflowRunState, context: WorkflowContext[WorkflowRunState]) -> None:
        """Call the sample agent, persist the result, and send state to finalize."""
        workflow_request = self._get_workflow_request(workflow_run_state.workflow_execution_id)
        payload = AgentRequestPayload(input_text=workflow_request.input_text, metadata=workflow_request.metadata)
        response = await self.run_and_parse_response(payload)
        self._store_workflow_result(workflow_execution_id=workflow_run_state.workflow_execution_id, result_payload=response)
        await context.send_message(WorkflowRunState(workflow_execution_id=workflow_run_state.workflow_execution_id, previous_stage=self.id))
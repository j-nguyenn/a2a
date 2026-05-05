"""Simple A2A agent that deterministically echoes workflow input."""

from __future__ import annotations

from a2a.server.agent_execution import RequestContext
from a2a.server.events import EventQueue
from a2a.types import AgentSkill, Task, TaskArtifactUpdateEvent
from a2a.utils.artifact import new_data_artifact
from a2a.utils.parts import get_data_parts

from app.agents.core.a2a.base_agent_executor import BaseA2AAgentExecutor
from app.workflow.models.runtime import AgentRequestPayload, AgentResponsePayload


class SampleAgentExecutor(BaseA2AAgentExecutor):
    """Sample agent used to verify the A2A integration end to end."""

    async def handle_request(self, context: RequestContext, task: Task, event_queue: EventQueue) -> None:
        """Parse the incoming payload and return a simple processed response."""
        if not context.message or not context.message.parts:
            raise ValueError("Request did not contain any message parts")

        data_parts = get_data_parts(context.message.parts)
        if not data_parts:
            raise ValueError("Request did not contain any data parts")

        payload = AgentRequestPayload.model_validate(data_parts[0])
        response = AgentResponsePayload(
            processed_text=f"Processed: {payload.input_text}",
            metadata=payload.metadata,
        )
        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                task_id=task.id,
                context_id=context.context_id or "",
                artifact=new_data_artifact(name="result", data=response.model_dump(mode="json")),
            )
        )

    def get_agent_skills(self) -> list[AgentSkill]:
        """Return the skills advertised by the sample agent."""
        return [
            AgentSkill(
                id="process_text_payload",
                name="Process Text Payload",
                description="Accepts a text payload and returns a processed response.",
                tags=["template", "sample"],
                examples=[],
            )
        ]
"""Generic A2A server-side executor without product-specific dependencies."""

from __future__ import annotations

from abc import ABC, abstractmethod

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types import AgentCapabilities, AgentCard, AgentSkill, Task, TaskState, TaskStatus, TaskStatusUpdateEvent, TransportProtocol
from a2a.utils.task import new_task


class BaseA2AAgentExecutor(AgentExecutor, ABC):
    """Common base class for simple A2A agents mounted in FastAPI."""

    def __init__(
        self,
        name: str,
        full_name: str,
        description: str,
        version: str,
    ) -> None:
        self.name = name
        self.full_name = full_name
        self.description = description
        self.version = version

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        """Publish task lifecycle updates and delegate the actual request handling."""
        if not context.message:
            raise ValueError("No message to process in context")

        task = context.current_task or new_task(context.message)
        await event_queue.enqueue_event(task)
        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=task.id,
                context_id=context.context_id or "",
                status=TaskStatus(state=TaskState.working),
                final=False,
            )
        )
        await self.handle_request(context, task, event_queue)
        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=task.id,
                context_id=context.context_id or "",
                status=TaskStatus(state=TaskState.completed),
                final=True,
            )
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        """A2A cancel is intentionally not implemented in the minimal template."""
        raise NotImplementedError("Cancel is not implemented in this template")

    @abstractmethod
    async def handle_request(self, context: RequestContext, task: Task, event_queue: EventQueue) -> None:
        """Handle one incoming request and enqueue a response artifact."""

    @abstractmethod
    def get_agent_skills(self) -> list[AgentSkill]:
        """Return the skills advertised by this agent."""

    def build_agent_card(self, agent_url: str) -> AgentCard:
        """Build the A2A agent card served for discovery."""
        return AgentCard(
            name=self.name,
            url=agent_url,
            description=self.description,
            version=self.version,
            capabilities=AgentCapabilities(push_notifications=False, streaming=False),
            preferred_transport=TransportProtocol.jsonrpc,
            default_input_modes=["application/json"],
            default_output_modes=["application/json"],
            skills=self.get_agent_skills(),
        )
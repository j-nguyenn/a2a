"""A2A request handler factory backed by in-memory task storage."""

from a2a.server.request_handlers import DefaultRequestHandler, RequestHandler
from a2a.server.tasks import InMemoryTaskStore

from app.agents.core.a2a.base_agent_executor import BaseA2AAgentExecutor


class A2ARequestHandler:
    """Build default request handlers for A2A agents."""

    @staticmethod
    def create_request_handler(agent_executor: BaseA2AAgentExecutor) -> RequestHandler:
        """Return a request handler with an in-memory task store."""
        return DefaultRequestHandler(agent_executor=agent_executor, task_store=InMemoryTaskStore())
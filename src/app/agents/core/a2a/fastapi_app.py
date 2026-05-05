"""FastAPI adapter for mounting A2A JSON-RPC agents."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from a2a.server.apps.jsonrpc import CallContextBuilder, JSONRPCApplication
from a2a.server.context import ServerCallContext
from a2a.server.request_handlers import RequestHandler
from a2a.types import AgentCard
from a2a.utils.constants import AGENT_CARD_WELL_KNOWN_PATH, DEFAULT_RPC_URL, EXTENDED_AGENT_CARD_PATH
from fastapi import APIRouter, FastAPI
from starlette.applications import Starlette

from app.agents.core.a2a.base_agent_executor import BaseA2AAgentExecutor
from app.agents.core.a2a.request_handler import A2ARequestHandler


class A2AFastApiApp(JSONRPCApplication):
    """Mount an A2A JSON-RPC application into an existing FastAPI app."""

    def __init__(
        self,
        fastapi_app: FastAPI,
        agent_card: AgentCard,
        http_handler: RequestHandler,
        extended_agent_card: AgentCard | None = None,
        context_builder: CallContextBuilder | None = None,
        card_modifier: Callable[[AgentCard], AgentCard] | None = None,
        extended_card_modifier: Callable[[AgentCard, ServerCallContext], AgentCard] | None = None,
    ) -> None:
        super().__init__(
            agent_card=agent_card,
            http_handler=http_handler,
            extended_agent_card=extended_agent_card,
            context_builder=context_builder,
            card_modifier=card_modifier,
            extended_card_modifier=extended_card_modifier,
        )
        self.fastapi_app = fastapi_app

    def build(
        self,
        agent_name: str,
        agent_card_url: str = AGENT_CARD_WELL_KNOWN_PATH,
        rpc_url: str = DEFAULT_RPC_URL,
        extended_agent_card_url: str = EXTENDED_AGENT_CARD_PATH,
        **kwargs: Any,
    ) -> Starlette:
        """Expose the agent card and JSON-RPC routes for one mounted agent."""
        del extended_agent_card_url
        del kwargs

        router = APIRouter(prefix=f"/a2a/{agent_name}", tags=[f"{agent_name} API (A2A)"])
        router.add_api_route(rpc_url, endpoint=self._handle_requests, name=f"{agent_name}_rpc", methods=["POST"])
        router.add_api_route(agent_card_url, endpoint=self._handle_get_agent_card, methods=["GET"], name=f"{agent_name}_agent_card")
        self.fastapi_app.include_router(router)
        return self.fastapi_app

    @staticmethod
    def mount(agent_executor: BaseA2AAgentExecutor, agent_base_url: str, app: FastAPI) -> None:
        """Build and mount the FastAPI endpoints for a single A2A agent."""
        request_handler = A2ARequestHandler.create_request_handler(agent_executor)
        agent_card = agent_executor.build_agent_card(agent_url=f"{agent_base_url}/a2a/{agent_executor.name}/")
        A2AFastApiApp(fastapi_app=app, agent_card=agent_card, http_handler=request_handler).build(agent_name=agent_executor.name)
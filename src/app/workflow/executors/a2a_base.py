"""Shared A2A client functionality for workflow stage executors."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from typing import Any, Generic, TypeVar

import httpx
from a2a.client import A2ACardResolver, ClientConfig, ClientEvent, ClientFactory
from a2a.types import AgentCard, Message
from pydantic import BaseModel

from app.workflow.data.protocol import WorkflowStorage
from app.workflow.executors.base import WorkflowExecutorBase

PayloadT = TypeVar("PayloadT", bound=BaseModel)
ResponseT = TypeVar("ResponseT")


class A2AExecutorBase(WorkflowExecutorBase, ABC, Generic[PayloadT, ResponseT]):
    """Base executor for workflow stages that call a remote A2A agent."""

    def __init__(self, executor_id: str, workflow_storage: WorkflowStorage, a2a_endpoint: str, timeout_seconds: float) -> None:
        super().__init__(executor_id=executor_id, workflow_storage=workflow_storage)
        if not a2a_endpoint:
            raise ValueError("a2a_endpoint must be provided")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be greater than 0")
        self._a2a_endpoint = a2a_endpoint.rstrip("/")
        self._timeout_seconds = timeout_seconds

    async def get_agent_card(self) -> AgentCard:
        """Discover the agent card for the configured A2A endpoint."""
        async with httpx.AsyncClient(timeout=self._timeout_seconds, trust_env=False) as http_client:
            resolver = A2ACardResolver(httpx_client=http_client, base_url=self._a2a_endpoint)
            return await resolver.get_agent_card()

    async def run(self, payload: PayloadT, http_client: httpx.AsyncClient) -> AsyncIterator[ClientEvent | Message]:
        """Send a message to the configured A2A agent."""
        resolver = A2ACardResolver(httpx_client=http_client, base_url=self._a2a_endpoint)
        agent_card = await resolver.get_agent_card()
        client_factory = ClientFactory(config=ClientConfig(streaming=False, httpx_client=http_client))
        client = client_factory.create(agent_card)
        return client.send_message(request=self.build_message(payload))

    @abstractmethod
    def build_message(self, payload: PayloadT) -> Message:
        """Build the outbound A2A message for the supplied payload."""

    async def run_and_parse_response(self, payload: PayloadT) -> ResponseT:
        """Send the request and convert the remote response into the expected type."""
        async with httpx.AsyncClient(timeout=self._timeout_seconds, trust_env=False) as http_client:
            raw_response = await self.run(payload, http_client=http_client)
            return await self.parse_response(raw_response)

    @abstractmethod
    async def parse_response(self, response: AsyncIterator[ClientEvent | Message]) -> ResponseT:
        """Parse A2A response data for the current stage."""
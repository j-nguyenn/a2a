"""A2A route registration for the sample agent."""

from __future__ import annotations

from fastapi import FastAPI

from app.agents.core.a2a.fastapi_app import A2AFastApiApp
from app.agents.sample import SampleAgentExecutor


def setup_a2a_agents(app: FastAPI, api_base_url: str) -> None:
    """Mount the sample A2A agent onto the shared FastAPI application."""
    sample_agent = SampleAgentExecutor(
        name="sample_agent",
        full_name="Sample Agent",
        description="Accepts text payloads and returns a deterministic response.",
        version="0.1.0",
    )
    A2AFastApiApp.mount(sample_agent, api_base_url.rstrip("/"), app)
"""FastAPI application entrypoint for the boilerplate template."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI

from app.core.error_handling import setup_error_handlers
from app.database.engine import initialize_database
from app.routes import setup_a2a_agents, setup_workflow_api

load_dotenv()


@asynccontextmanager
async def app_lifespan(_: FastAPI):
    """Initialize runtime infrastructure before serving requests."""
    initialize_database()
    yield


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    app = FastAPI(
        title="A2A Workflow SQL Template",
        version="0.1.0",
        description="Minimal boilerplate for A2A agents, workflow orchestration, SQL storage, and executors.",
        lifespan=app_lifespan,
    )
    setup_error_handlers(app)
    setup_workflow_api(app)
    setup_a2a_agents(app, os.getenv("API_BASE_URL", "http://127.0.0.1:8000"))
    return app


app = create_app()


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Return a simple process health probe."""
    return {"status": "ok"}


def main() -> None:
    """Run the development API server."""
    host = os.getenv("API_BASE_HOST", "0.0.0.0")
    port = int(os.getenv("API_BASE_PORT", "8000"))
    uvicorn.run("app.api:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
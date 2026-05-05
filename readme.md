# A2A Workflow SQL Template

Reusable boilerplate for an A2A agent + workflow orchestrator + SQL storage stack, served via FastAPI.

## Setup

- `python -m venv .venv; .\.venv\Scripts\Activate.ps1`
- `pip install -e ".[dev]"`
- `Copy-Item .env.example .env`
- `alembic upgrade head`
- `template-api`

Then open http://127.0.0.1:8000/docs or use [requests.http](requests.http).

## Architecture

```mermaid
flowchart LR
    Client([Client])

    subgraph FastAPI["FastAPI App (app.api)"]
        WorkflowAPI["/api/workflows<br/>routes/workflow.py"]
        A2AEndpoint["/a2a/sample_agent<br/>routes/a2a.py"]
        Health["/health"]
    end

    subgraph Runner["WorkflowRunner (agent-framework)"]
        Start["WorkflowStartExecutor"]
        Stage["SampleAgentStageExecutor"]
        Finalize["FinalizeExecutor"]
    end

    subgraph Agent["Sample A2A Agent"]
        Executor["SampleAgentExecutor"]
    end

    subgraph Storage["SQL Storage"]
        DB[("SQLAlchemy<br/>local.db / Postgres")]
    end

    Client -->|REST| WorkflowAPI
    Client -->|JSON-RPC| A2AEndpoint
    Client --> Health

    WorkflowAPI -->|create / read| DB
    WorkflowAPI -->|spawn task| Runner

    Start --> Stage --> Finalize
    Stage -->|A2A JSON-RPC| A2AEndpoint
    A2AEndpoint --> Executor

    Start -.persist stage.-> DB
    Stage -.persist stage.-> DB
    Finalize -.persist result.-> DB
```

### Components

- **`app.api`** — FastAPI entrypoint; wires routes, error handlers, DB init.
- **`app.routes.workflow`** — REST API to create workflows, trigger executions, poll status/result.
- **`app.routes.a2a`** — Mounts the sample A2A agent under `/a2a/sample_agent`.
- **`app.workflow.runner`** — Builds and runs a 3-stage `agent-framework` workflow, persists lifecycle events.
- **`app.workflow.executors`** — `start` → `agent_stage` (calls A2A agent) → `finalize`.
- **`app.agents.sample`** — Example A2A agent that echoes a processed payload.
- **`app.workflow.data.sql`** — SQLAlchemy storage implementation; migrations in `alembic/`.

### Request flow

1. `POST /api/workflows` persists a workflow definition.
2. `POST /api/workflows/{id}/execute` creates an execution row and spawns `WorkflowRunner.run` as a background task.
3. The runner streams events from `agent-framework`; the agent stage calls the sample A2A agent over JSON-RPC.
4. Stage and execution status updates are written to SQL as events arrive.
5. `GET /api/workflows/{id}` and `/result` return the latest status and finalized payload.

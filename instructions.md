---
title: Boilerplate File Guide
description: Reference guide for every file included in the reusable A2A, workflow, SQL, and executor boilerplate template
author: GitHub Copilot
ms.date: 2026-05-05
ms.topic: reference
keywords:
  - boilerplate
  - a2a
  - workflow
  - sql
  - executor
estimated_reading_time: 8
---

## Overview

This boilerplate keeps the smallest reusable slice of the original repository.
It includes a FastAPI app, a mounted A2A agent, an agent-framework workflow,
SQL-backed workflow persistence, and Alembic migration scaffolding.

Use this guide when you want to swap the sample agent and workflow logic for
project-specific behavior without re-learning the file layout.

## Root Files

| File | Purpose |
|------|---------|
| `pyproject.toml` | Defines the template package metadata, runtime dependencies, optional development dependencies, and the `template-api` entrypoint. |
| `.env.example` | Shows the minimum environment variables required to run the template locally. |
| `alembic.ini` | Configures Alembic so database migrations can resolve the migration folder and database URL. |
| `BOILERPLATE_FILE_GUIDE.md` | Documents the full template file layout and the responsibility of each file. |

## Alembic Files

| File | Purpose |
|------|---------|
| `alembic/env.py` | Loads the template SQLAlchemy metadata and configures offline or online Alembic migrations. |
| `alembic/script.py.mako` | Provides the Alembic revision template used when generating new migration files. |
| `alembic/versions/0001_initial_workflow_tables.py` | Creates the initial workflow, execution, stage, and result tables required by the boilerplate. |

## Package Root

| File | Purpose |
|------|---------|
| `src/boilerplate_app/__init__.py` | Exposes the FastAPI app factory as the package-level public entrypoint. |
| `src/boilerplate_app/api.py` | Builds the FastAPI app, initializes the database on startup, registers workflow routes, mounts the sample A2A agent, and exposes the health endpoint. |

## Core Package

| File | Purpose |
|------|---------|
| `src/boilerplate_app/core/__init__.py` | Re-exports the shared API error helpers. |
| `src/boilerplate_app/core/errors.py` | Defines the structured API error type plus helper constructors for not found and conflict responses. |
| `src/boilerplate_app/core/error_handling.py` | Registers FastAPI exception handlers and converts validation and application errors into the shared error response schema. |

## Database Package

| File | Purpose |
|------|---------|
| `src/boilerplate_app/database/__init__.py` | Exposes database settings for runtime code and Alembic migration code. |
| `src/boilerplate_app/database/config.py` | Resolves the database connection string from environment variables. |
| `src/boilerplate_app/database/engine.py` | Creates the SQLAlchemy engine, caches it, and initializes the database schema for local bootstrap scenarios. |
| `src/boilerplate_app/database/session.py` | Builds the SQLAlchemy session factory and exposes a safe session context manager. |

## API Models

| File | Purpose |
|------|---------|
| `src/boilerplate_app/models/__init__.py` | Re-exports public request and response models used by the API surface. |
| `src/boilerplate_app/models/constants.py` | Defines shared workflow status enums, stage names, and framework event mappings. |
| `src/boilerplate_app/models/requests.py` | Defines the workflow creation and execution request bodies. |
| `src/boilerplate_app/models/responses.py` | Defines the error, workflow status, workflow creation, and workflow result response models. |

## Routes Package

| File | Purpose |
|------|---------|
| `src/boilerplate_app/routes/__init__.py` | Re-exports the functions that register workflow routes and A2A routes. |
| `src/boilerplate_app/routes/a2a.py` | Instantiates the sample A2A agent and mounts it on the FastAPI app. |
| `src/boilerplate_app/routes/workflow.py` | Exposes the workflow API endpoints to create a workflow, execute it, inspect its latest status, and fetch the latest final result. |

## A2A Agent Package

### Core A2A Files

| File | Purpose |
|------|---------|
| `src/boilerplate_app/agents/core/a2a/__init__.py` | Re-exports the reusable A2A mounting primitives. |
| `src/boilerplate_app/agents/core/a2a/base_agent_executor.py` | Defines the generic server-side A2A executor base class that publishes task lifecycle updates and builds the agent card. |
| `src/boilerplate_app/agents/core/a2a/fastapi_app.py` | Adapts the A2A JSON-RPC application so it can be mounted into a FastAPI app. |
| `src/boilerplate_app/agents/core/a2a/request_handler.py` | Builds the default A2A request handler with an in-memory task store. |

### Sample Agent Files

| File | Purpose |
|------|---------|
| `src/boilerplate_app/agents/sample/__init__.py` | Re-exports the sample agent executor. |
| `src/boilerplate_app/agents/sample/sample_agent_executor.py` | Implements the minimal sample A2A agent that accepts a JSON payload and returns a deterministic processed response. |

## Workflow Package

| File | Purpose |
|------|---------|
| `src/boilerplate_app/workflow/__init__.py` | Marks the workflow package boundary. |
| `src/boilerplate_app/workflow/runner.py` | Builds the fixed three-stage workflow graph and updates SQL state from agent-framework workflow events. |

## Workflow Data Layer

| File | Purpose |
|------|---------|
| `src/boilerplate_app/workflow/data/__init__.py` | Marks the workflow data package boundary. |
| `src/boilerplate_app/workflow/data/factory.py` | Creates the default SQL-backed workflow storage implementation. |
| `src/boilerplate_app/workflow/data/protocol.py` | Defines the storage contract used by the API and workflow executors. |
| `src/boilerplate_app/workflow/data/sql/__init__.py` | Marks the SQL workflow storage package boundary. |
| `src/boilerplate_app/workflow/data/sql/models.py` | Defines the SQLAlchemy ORM models for workflow records, execution records, stage records, and stage result revisions. |
| `src/boilerplate_app/workflow/data/sql/storage.py` | Implements the storage protocol with SQLAlchemy and enforces one active execution per workflow. |

## Workflow Executors

| File | Purpose |
|------|---------|
| `src/boilerplate_app/workflow/executors/__init__.py` | Marks the workflow executors package boundary. |
| `src/boilerplate_app/workflow/executors/base.py` | Defines the common workflow executor base class with helpers for reading and writing persisted stage results. |
| `src/boilerplate_app/workflow/executors/a2a_base.py` | Defines the shared A2A client behavior used by workflow stages that call remote A2A agents. |
| `src/boilerplate_app/workflow/executors/start.py` | Implements the start stage that forwards the runtime state into the next workflow node. |
| `src/boilerplate_app/workflow/executors/agent_stage.py` | Loads the stored workflow input, builds the sample agent request, calls the mounted A2A agent, and persists the agent response. |
| `src/boilerplate_app/workflow/executors/finalize.py` | Reads the upstream agent result and persists the final workflow payload that the API exposes. |

## Workflow Models

| File | Purpose |
|------|---------|
| `src/boilerplate_app/workflow/models/__init__.py` | Marks the workflow models package boundary. |
| `src/boilerplate_app/workflow/models/errors.py` | Defines the workflow execution conflict error raised when a duplicate active execution is requested. |
| `src/boilerplate_app/workflow/models/runtime.py` | Defines the runtime payloads passed between executors and across the A2A boundary. |
| `src/boilerplate_app/workflow/models/storage.py` | Defines the Pydantic record types returned by the storage layer. |

## Workflow Utilities

| File | Purpose |
|------|---------|
| `src/boilerplate_app/workflow/utility/__init__.py` | Marks the workflow utility package boundary. |
| `src/boilerplate_app/workflow/utility/a2a_response_parser.py` | Extracts JSON payloads from A2A response streams and validates them against expected response models. |

## Runtime Flow

1. `src/boilerplate_app/api.py` starts the FastAPI app and mounts routes.
2. `src/boilerplate_app/routes/workflow.py` creates and executes workflows.
3. `src/boilerplate_app/workflow/data/sql/storage.py` persists workflow and execution state.
4. `src/boilerplate_app/workflow/runner.py` builds and runs the workflow graph.
5. `src/boilerplate_app/workflow/executors/agent_stage.py` calls the sample A2A agent.
6. `src/boilerplate_app/agents/sample/sample_agent_executor.py` returns a deterministic response.
7. `src/boilerplate_app/workflow/executors/finalize.py` stores the final result.
8. `src/boilerplate_app/routes/workflow.py` serves the latest execution status and final payload.

## What You Usually Replace

You can keep most of the infrastructure files unchanged when starting a new
project. In practice, these files are the normal replacement points:

* `src/boilerplate_app/agents/sample/sample_agent_executor.py`
* `src/boilerplate_app/workflow/executors/agent_stage.py`
* `src/boilerplate_app/workflow/executors/finalize.py`
* `src/boilerplate_app/workflow/models/runtime.py`
* `src/boilerplate_app/models/requests.py`
* `src/boilerplate_app/models/responses.py`
* `src/boilerplate_app/models/constants.py`

The remaining files mostly provide hosting, orchestration, storage, and routing
plumbing.
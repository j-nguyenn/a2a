"""Helpers for parsing data responses from A2A agents."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TypeVar, cast

from a2a.client import ClientEvent
from a2a.types import Artifact, DataPart, Message, Part, Task, TaskArtifactUpdateEvent

TExpectedResponse = TypeVar("TExpectedResponse")


def extract_data_from_parts(parts: list[Part]) -> list[dict]:
    """Extract JSON payloads from A2A message parts."""
    extracted_data: list[dict] = []
    for part in parts:
        if isinstance(part.root, DataPart):
            extracted_data.append(part.root.data)
    return extracted_data


def extract_data_from_artifacts(artifacts: list[Artifact] | None) -> list[dict]:
    """Extract JSON payloads from task artifacts."""
    if not artifacts:
        return []
    extracted_data: list[dict] = []
    for artifact in artifacts:
        extracted_data.extend(extract_data_from_parts(artifact.parts))
    return extracted_data


async def parse_data_response(response: AsyncIterator[ClientEvent | Message]) -> list[dict]:
    """Collect all JSON payloads returned by an A2A response stream."""
    extracted_data: list[dict] = []

    async for event in response:
        if isinstance(event, Message):
            extracted_data.extend(extract_data_from_parts(event.parts))
            continue

        task, update_event = event
        if isinstance(task, Task):
            extracted_data.extend(extract_data_from_artifacts(task.artifacts))
        if isinstance(update_event, TaskArtifactUpdateEvent):
            extracted_data.extend(extract_data_from_parts(update_event.artifact.parts))

    if not extracted_data:
        raise ValueError("No data content found in A2A response.")

    return extracted_data


async def parse_single_data_response(response: AsyncIterator[ClientEvent | Message], expected_type: type[TExpectedResponse]) -> TExpectedResponse:
    """Parse one JSON payload and coerce it to the supplied type."""
    data_parts = await parse_data_response(response)
    if len(data_parts) != 1:
        raise ValueError("Expected exactly one data part in A2A response.")

    first_data_part = data_parts[0]
    if expected_type is dict:
        return cast(TExpectedResponse, first_data_part)

    model_validate = getattr(expected_type, "model_validate", None)
    if callable(model_validate):
        return cast(TExpectedResponse, model_validate(first_data_part))

    if not isinstance(first_data_part, expected_type):
        raise ValueError(f"Expected data part to be of type {expected_type.__name__}")
    return cast(TExpectedResponse, first_data_part)
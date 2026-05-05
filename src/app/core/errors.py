"""Shared API error definitions."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class ApiError(Exception):
    """Structured API error surfaced by route handlers."""

    status_code: int
    code: str
    message: str
    details: list[dict[str, str]] = field(default_factory=list)


def not_found_error(resource_name: str, resource_id: str) -> ApiError:
    """Create a not-found API error."""
    return ApiError(
        status_code=404,
        code="not_found",
        message=f"{resource_name} was not found.",
        details=[{"field": resource_name, "issue": resource_id}],
    )


def conflict_error(message: str) -> ApiError:
    """Create a conflict API error."""
    return ApiError(status_code=409, code="conflict", message=message)
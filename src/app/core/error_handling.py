"""FastAPI exception handling setup."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, cast

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.errors import ApiError
from app.models.responses import ErrorBody, ErrorDetail, ErrorResponse


def _build_error_response(
    status_code: int,
    *,
    code: str,
    message: str,
    details: Sequence[ErrorDetail | dict[str, str]] | None = None,
) -> JSONResponse:
    """Serialize an error response in the shared API format."""
    payload = ErrorResponse(error=ErrorBody(code=code, message=message, details=list(details or [])))
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))


async def api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
    """Return structured responses for expected API errors."""
    return _build_error_response(
        exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


async def request_validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    """Normalize FastAPI validation errors into the shared response schema."""
    details = [ErrorDetail(field=".".join(str(part) for part in error["loc"] if part != "body"), issue=error["msg"]) for error in exc.errors()]
    return _build_error_response(
        status.HTTP_400_BAD_REQUEST,
        code="validation_error",
        message="Input validation failed.",
        details=details,
    )


def setup_error_handlers(app: FastAPI) -> None:
    """Register the shared exception handlers on the FastAPI application."""
    app.add_exception_handler(ApiError, cast(Any, api_error_handler))
    app.add_exception_handler(RequestValidationError, cast(Any, request_validation_handler))
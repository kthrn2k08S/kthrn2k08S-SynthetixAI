"""Unified APIError exception hierarchy and FastAPI exception handlers."""

from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Base domain exception serialized into unified APIErrorResponse JSON."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


class ValidationNotFoundError(AppError):
    """Raised when a validationId does not exist or has expired."""

    def __init__(self, validation_id: str) -> None:
        super().__init__(
            status_code=404,
            code="VALIDATION_NOT_FOUND",
            message=f"Validation run '{validation_id}' was not found.",
        )


class IdempotencyConflictError(AppError):
    """Raised when an identical Idempotency-Key is currently in flight."""

    def __init__(self) -> None:
        super().__init__(
            status_code=409,
            code="VALIDATION_IN_PROGRESS",
            message="A validation request with this Idempotency-Key is already running.",
        )


class IdempotencyMismatchError(AppError):
    """Raised when an Idempotency-Key is reused with a different payload."""

    def __init__(self) -> None:
        super().__init__(
            status_code=422,
            code="IDEMPOTENCY_KEY_REUSED",
            message="Idempotency-Key was reused with a different request payload.",
        )


class UpstreamProviderError(AppError):
    """Raised when the configured LLM provider fails unrecoverably."""

    def __init__(
        self,
        message: str = "Upstream evaluation provider failed.",
        *,
        status_code: int = 502,
        code: str = "UPSTREAM_PROVIDER_ERROR",
    ) -> None:
        super().__init__(
            status_code=status_code,
            code=code,
            message=message,
        )


class RateLimitExceededError(UpstreamProviderError):
    """Raised when upstream LLM rate limits (429) persist across retries and fallbacks."""

    def __init__(
        self,
        message: str = "Upstream LLM rate limit exceeded (429).",
        *,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=429,
            code="RATE_LIMIT_EXCEEDED",
        )
        self.retry_after = retry_after


def build_error_payload(
    *,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    """Build the unified APIErrorResponse JSON envelope."""
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "requestId": request_id or str(uuid4()),
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Register consistent JSON error handlers across all routes."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        req_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=exc.status_code,
            content=build_error_payload(
                code=exc.code,
                message=exc.message,
                details=exc.details,
                request_id=req_id,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        req_id = getattr(request.state, "request_id", None)
        safe_errors = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": str(err.get("msg", "Invalid value")),
                "type": str(err.get("type", "value_error")),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=build_error_payload(
                code="VALIDATION_ERROR",
                message="Request payload validation failed.",
                details={"fields": safe_errors},
                request_id=req_id,
            ),
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        req_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=exc.status_code,
            content=build_error_payload(
                code=f"HTTP_{exc.status_code}",
                message=str(exc.detail) if exc.detail else "Request failed.",
                request_id=req_id,
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        req_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=500,
            content=build_error_payload(
                code="INTERNAL_SERVER_ERROR",
                message="An unexpected internal error occurred.",
                request_id=req_id,
            ),
        )

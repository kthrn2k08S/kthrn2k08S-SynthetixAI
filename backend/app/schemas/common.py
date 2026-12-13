"""Shared strict Pydantic base classes, enums, pagination, and error schemas."""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """Strict Pydantic v2 base model emitting camelCase JSON wire payloads."""

    model_config = ConfigDict(
        strict=True,
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )


class SourceDomain(StrEnum):
    """Five parallel retrieval agent domains."""

    GITHUB = "GITHUB"
    ACADEMIC = "ACADEMIC"
    GOOGLE_SCHOLAR = "GOOGLE_SCHOLAR"
    PATENT = "PATENT"
    MARKET_NEWS = "MARKET_NEWS"


class AgentExecutionStatus(StrEnum):
    """Per-agent retrieval execution lifecycle status."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    EMPTY = "EMPTY"
    FAILED = "FAILED"
    TIMED_OUT = "TIMED_OUT"


class DebateRole(StrEnum):
    """Sequential adversarial debate roles."""

    PROPONENT = "PROPONENT"
    OPPONENT = "OPPONENT"
    JUDGE = "JUDGE"


class VerdictClassification(StrEnum):
    """Explicit Judge determination."""

    ALREADY_SOLVED = "ALREADY_SOLVED"
    UNSOLVED = "UNSOLVED"


class ValidationRunStatus(StrEnum):
    """Overall validation run state machine."""

    QUEUED = "QUEUED"
    RETRIEVING = "RETRIEVING"
    DEBATING_PROPONENT = "DEBATING_PROPONENT"
    DEBATING_OPPONENT = "DEBATING_OPPONENT"
    DEBATING_JUDGE = "DEBATING_JUDGE"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class PaginationMeta(CamelModel):
    """Pagination metadata for matched prior-art collections."""

    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)


class APIErrorDetail(CamelModel):
    """Structured error body shared across HTTP errors and SSE failure events."""

    code: str = Field(min_length=1)
    message: str = Field(min_length=1)
    details: dict[str, Any] | None = None
    request_id: str | None = None


class APIErrorResponse(CamelModel):
    """Top-level error envelope."""

    error: APIErrorDetail

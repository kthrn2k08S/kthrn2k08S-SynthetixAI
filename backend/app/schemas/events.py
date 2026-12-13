"""Typed SSE progress event schemas mirrored in TypeScript ValidationProgressEvent."""

from typing import Annotated, Literal

from pydantic import Field

from app.schemas.common import AgentExecutionStatus, APIErrorDetail, CamelModel, SourceDomain
from app.schemas.debate import DebateTurn
from app.schemas.validation import OpponentArgument, ProponentArgument, ValidationReport


class RunQueuedEvent(CamelModel):
    type: Literal["RUN_QUEUED"] = "RUN_QUEUED"
    validation_id: str


class SwarmStartedEvent(CamelModel):
    type: Literal["SWARM_STARTED"] = "SWARM_STARTED"
    domains: list[SourceDomain]


class AgentStartedEvent(CamelModel):
    type: Literal["AGENT_STARTED"] = "AGENT_STARTED"
    domain: SourceDomain
    query_used: str


class AgentCompletedEvent(CamelModel):
    type: Literal["AGENT_COMPLETED"] = "AGENT_COMPLETED"
    domain: SourceDomain
    status: AgentExecutionStatus
    match_count: int = Field(ge=0)
    duration_ms: int = Field(ge=0)
    highlight_title: str | None = None
    error_message: str | None = None


class DebateStageStartedEvent(CamelModel):
    type: Literal["DEBATE_STAGE_STARTED"] = "DEBATE_STAGE_STARTED"
    stage: Literal["PROPONENT", "OPPONENT", "JUDGE"]


class DebateProponentCompletedEvent(CamelModel):
    type: Literal["DEBATE_PROPONENT_COMPLETED"] = "DEBATE_PROPONENT_COMPLETED"
    argument: ProponentArgument


class DebateOpponentCompletedEvent(CamelModel):
    type: Literal["DEBATE_OPPONENT_COMPLETED"] = "DEBATE_OPPONENT_COMPLETED"
    argument: OpponentArgument


class DebateTurnCompletedEvent(CamelModel):
    type: Literal["DEBATE_TURN_COMPLETED"] = "DEBATE_TURN_COMPLETED"
    turn: DebateTurn


class ValidationCompletedEvent(CamelModel):
    type: Literal["VALIDATION_COMPLETED"] = "VALIDATION_COMPLETED"
    report: ValidationReport


class ValidationFailedEvent(CamelModel):
    type: Literal["VALIDATION_FAILED"] = "VALIDATION_FAILED"
    error: APIErrorDetail


ValidationProgressEvent = Annotated[
    RunQueuedEvent
    | SwarmStartedEvent
    | AgentStartedEvent
    | AgentCompletedEvent
    | DebateStageStartedEvent
    | DebateProponentCompletedEvent
    | DebateOpponentCompletedEvent
    | DebateTurnCompletedEvent
    | ValidationCompletedEvent
    | ValidationFailedEvent,
    Field(discriminator="type"),
]

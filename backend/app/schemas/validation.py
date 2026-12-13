"""Strict Pydantic v2 schemas for validation requests, debate stages, and verdicts."""

from datetime import datetime
from typing import Literal

from pydantic import Field, HttpUrl, field_validator, model_validator

from app.schemas.common import (
    APIErrorDetail,
    CamelModel,
    PaginationMeta,
    SourceDomain,
    ValidationRunStatus,
    VerdictClassification,
)
from app.schemas.debate import DebateTurn
from app.schemas.retrieval import RetrievalSwarmResult


class ValidationCreateInput(CamelModel):
    """User submission payload validated at API ingress."""

    problem_statement: str = Field(min_length=20, max_length=5000)
    focus_area: str | None = Field(default=None, max_length=120)

    @field_validator("problem_statement", mode="before")
    @classmethod
    def strip_and_require_text(cls, value: object) -> object:
        """Trim surrounding whitespace before enforcing min/max length."""
        if not isinstance(value, str):
            return value
        cleaned = value.strip()
        if len(cleaned) < 20:
            raise ValueError(
                "Problem statement must contain at least 20 non-whitespace characters."
            )
        return cleaned

    @field_validator("focus_area", mode="before")
    @classmethod
    def strip_optional_focus(cls, value: object) -> object:
        """Normalize blank focus_area to None."""
        if value is None:
            return None
        if not isinstance(value, str):
            return value
        cleaned = value.strip()
        return cleaned or None


class ValidationAcceptedResponse(CamelModel):
    """202 Accepted response returned when a validation run starts."""

    validation_id: str = Field(min_length=1)
    status: ValidationRunStatus
    events_url: str = Field(min_length=1)
    result_url: str = Field(min_length=1)


class ProponentArgument(CamelModel):
    """Debate Stage 1 output: feasibility and constructive strengths."""

    role: Literal["PROPONENT"] = "PROPONENT"
    thesis: str = Field(min_length=20, max_length=1000)
    supporting_points: list[str] = Field(min_length=2, max_length=6)
    feasibility_highlights: list[str] = Field(min_length=1, max_length=4)
    cited_evidence_ids: list[str] = Field(default_factory=list)


class OpponentArgument(CamelModel):
    """Debate Stage 2 output: flaws, saturation, duplicates, and rebuttal."""

    role: Literal["OPPONENT"] = "OPPONENT"
    thesis: str = Field(min_length=20, max_length=1000)
    flaws_and_risks: list[str] = Field(min_length=2, max_length=6)
    saturation_signals: list[str] = Field(min_length=1, max_length=4)
    duplicate_projects: list[str] = Field(default_factory=list)
    rebuttal_to_proponent: str = Field(min_length=20, max_length=1000)
    cited_evidence_ids: list[str] = Field(default_factory=list)


class ActionableRecommendation(CamelModel):
    """Single ranked uniqueness recommendation (ranks 1..10)."""

    rank: int = Field(ge=1, le=10)
    title: str = Field(min_length=5, max_length=120)
    action: str = Field(min_length=20, max_length=600)
    differentiation_impact: str = Field(min_length=10, max_length=400)


class MatchedPriorArt(CamelModel):
    """Prior-art entry evaluated and ordered by the Judge."""

    evidence_id: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=300)
    source_domain: SourceDomain
    canonical_url: HttpUrl
    canonical_identifier: str = Field(min_length=1, max_length=200)
    summary: str = Field(min_length=1, max_length=800)
    similarity_score: int = Field(ge=0, le=100)
    overlap_reason: str = Field(min_length=10, max_length=400)


class ValidationVerdict(CamelModel):
    """Debate Stage 3 output: Judge evaluation, scores, verdict, and 10 recommendations."""

    role: Literal["JUDGE"] = "JUDGE"
    overall_similarity_percentage: int = Field(ge=0, le=100)
    viability_novelty_rating: int = Field(ge=1, le=10)
    verdict: VerdictClassification
    verdict_rationale: str = Field(min_length=30, max_length=1500)
    matched_items: list[MatchedPriorArt] = Field(default_factory=list)
    recommendations: list[ActionableRecommendation] = Field(min_length=10, max_length=10)
    judge_synthesis: str = Field(min_length=30, max_length=1500)

    @model_validator(mode="after")
    def validate_ordering_and_ranks(self) -> "ValidationVerdict":
        """Enforce descending similarity ordering and contiguous 1..10 recommendation ranks."""
        scores = [item.similarity_score for item in self.matched_items]
        if scores != sorted(scores, reverse=True):
            raise ValueError("matched_items must be sorted descending by similarity_score.")
        ranks = [rec.rank for rec in self.recommendations]
        if sorted(ranks) != list(range(1, 11)):
            raise ValueError("recommendations must have unique contiguous ranks 1 through 10.")
        if ranks != list(range(1, 11)):
            self.recommendations = sorted(self.recommendations, key=lambda rec: rec.rank)
        return self


class ValidationReport(CamelModel):
    """Complete validation run state and partial/final deliverables."""

    validation_id: str = Field(min_length=1)
    problem_statement: str = Field(min_length=20, max_length=5000)
    status: ValidationRunStatus
    created_at: datetime
    completed_at: datetime | None = None
    retrieval: RetrievalSwarmResult | None = None
    proponent: ProponentArgument | None = None
    opponent: OpponentArgument | None = None
    verdict: ValidationVerdict | None = None
    rounds: list[DebateTurn] = Field(default_factory=list)
    matched_items_pagination: PaginationMeta | None = None
    error: APIErrorDetail | None = None


class HealthResponse(CamelModel):
    """GET /api/v1/health payload."""

    status: Literal["OK"] = "OK"
    llm_provider: Literal["GEMINI", "OPENAI"]
    version: str = Field(min_length=1)

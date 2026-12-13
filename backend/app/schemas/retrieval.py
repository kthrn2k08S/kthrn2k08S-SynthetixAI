"""Strict Pydantic v2 schemas for the 5-agent parallel Retrieval Swarm."""

from typing import Literal

from pydantic import Field, HttpUrl, model_validator

from app.schemas.common import AgentExecutionStatus, CamelModel, SourceDomain

MetadataScalar = str | int | float | bool


class RetrievedEvidenceItem(CamelModel):
    """A single prior-art item returned by one of the 5 retrieval agents."""

    evidence_id: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=300)
    source_domain: SourceDomain
    canonical_url: HttpUrl
    canonical_identifier: str = Field(min_length=1, max_length=200)
    summary: str = Field(min_length=1, max_length=800)
    similarity_score: int = Field(ge=0, le=100)
    published_or_updated_at: str | None = Field(default=None, max_length=64)
    metadata: dict[str, MetadataScalar] = Field(default_factory=dict)


class AgentRetrievalSummary(CamelModel):
    """Execution summary and retrieved items for one retrieval agent."""

    source_domain: SourceDomain
    status: AgentExecutionStatus
    query_used: str = Field(min_length=1, max_length=300)
    items: list[RetrievedEvidenceItem] = Field(default_factory=list, max_length=8)
    duration_ms: int = Field(ge=0)
    error_message: str | None = Field(default=None, max_length=300)


class RetrievalSwarmResult(CamelModel):
    """Aggregated output of all 5 parallel retrieval agents."""

    agents: list[AgentRetrievalSummary] = Field(min_length=5, max_length=5)
    aggregated_items: list[RetrievedEvidenceItem] = Field(default_factory=list)
    has_partial_failures: bool
    failed_domains: list[SourceDomain] = Field(default_factory=list)
    total_duration_ms: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_swarm_invariants(self) -> "RetrievalSwarmResult":
        """Ensure all 5 domains are present once and aggregated items are sorted descending."""
        domains = [agent.source_domain for agent in self.agents]
        expected = set(SourceDomain)
        if len(domains) != 5 or set(domains) != expected:
            raise ValueError("RetrievalSwarmResult.agents must cover all 5 SourceDomain values.")
        scores = [item.similarity_score for item in self.aggregated_items]
        if scores != sorted(scores, reverse=True):
            raise ValueError("aggregated_items must be sorted descending by similarity_score.")
        return self


# Re-export Literal helper if needed by callers
_ALL_DOMAINS: tuple[
    Literal["GITHUB", "ACADEMIC", "GOOGLE_SCHOLAR", "PATENT", "MARKET_NEWS"], ...
] = (
    "GITHUB",
    "ACADEMIC",
    "GOOGLE_SCHOLAR",
    "PATENT",
    "MARKET_NEWS",
)

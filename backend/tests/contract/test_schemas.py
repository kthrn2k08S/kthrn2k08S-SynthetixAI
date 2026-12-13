"""Contract tests for strict Pydantic v2 schemas (5-agent swarm & 10-rec verdict)."""

import pytest
from pydantic import ValidationError

from app.schemas.common import AgentExecutionStatus, SourceDomain, VerdictClassification
from app.schemas.retrieval import (
    AgentRetrievalSummary,
    RetrievalSwarmResult,
    RetrievedEvidenceItem,
)
from app.schemas.validation import (
    ActionableRecommendation,
    MatchedPriorArt,
    OpponentArgument,
    ProponentArgument,
    ValidationCreateInput,
    ValidationVerdict,
)


def _make_item(domain: SourceDomain, idx: int, score: int) -> RetrievedEvidenceItem:
    return RetrievedEvidenceItem(
        evidence_id=f"ev-{domain.value.lower()}-{idx}",
        title=f"Sample {domain.value} Match {idx}",
        source_domain=domain,
        canonical_url=f"https://example.com/{domain.value.lower()}/{idx}",
        canonical_identifier=f"{domain.value}-{idx}",
        summary="Relevant prior art summary for validation testing.",
        similarity_score=score,
    )


def _make_recommendations() -> list[ActionableRecommendation]:
    return [
        ActionableRecommendation(
            rank=i,
            title=f"Differentiation Move {i}",
            action=(
                f"Implement concrete unique capability number {i} "
                "targeting underserved workflows."
            ),
            differentiation_impact=f"Reduces direct overlap with incumbents by focus {i}.",
        )
        for i in range(1, 11)
    ]


def test_validation_create_input_bounds() -> None:
    valid = ValidationCreateInput(problemStatement="  " + ("A" * 25) + "  ")
    assert len(valid.problem_statement) == 25

    with pytest.raises(ValidationError):
        ValidationCreateInput(problemStatement="   too short   ")

    with pytest.raises(ValidationError):
        ValidationCreateInput(problemStatement="x" * 5001)

    with pytest.raises(ValidationError):
        ValidationCreateInput(problemStatement="A" * 30, unexpectedField="nope")  # type: ignore[call-arg]


def test_retrieval_swarm_requires_all_five_domains_and_descending_order() -> None:
    items = [
        _make_item(SourceDomain.GITHUB, 1, 88),
        _make_item(SourceDomain.GOOGLE_SCHOLAR, 1, 74),
    ]
    agents = [
        AgentRetrievalSummary(
            source_domain=SourceDomain.GITHUB,
            status=AgentExecutionStatus.SUCCEEDED,
            query_used="ai review",
            items=[items[0]],
            duration_ms=120,
        ),
        AgentRetrievalSummary(
            source_domain=SourceDomain.ACADEMIC,
            status=AgentExecutionStatus.EMPTY,
            query_used="ai review",
            items=[],
            duration_ms=140,
        ),
        AgentRetrievalSummary(
            source_domain=SourceDomain.GOOGLE_SCHOLAR,
            status=AgentExecutionStatus.SUCCEEDED,
            query_used="ai review",
            items=[items[1]],
            duration_ms=160,
        ),
        AgentRetrievalSummary(
            source_domain=SourceDomain.PATENT,
            status=AgentExecutionStatus.EMPTY,
            query_used="ai review",
            items=[],
            duration_ms=180,
        ),
        AgentRetrievalSummary(
            source_domain=SourceDomain.MARKET_NEWS,
            status=AgentExecutionStatus.EMPTY,
            query_used="ai review",
            items=[],
            duration_ms=190,
        ),
    ]
    swarm = RetrievalSwarmResult(
        agents=agents,
        aggregated_items=items,
        has_partial_failures=False,
        failed_domains=[],
        total_duration_ms=200,
    )
    dumped = swarm.model_dump(by_alias=True)
    assert "aggregatedItems" in dumped
    assert len(dumped["agents"]) == 5

    # Unsorted aggregated_items must fail strict validation
    with pytest.raises(ValidationError):
        RetrievalSwarmResult(
            agents=agents,
            aggregated_items=[items[1], items[0]],
            has_partial_failures=False,
            failed_domains=[],
            total_duration_ms=200,
        )


def test_validation_verdict_enforces_bounds_and_ten_ranked_recommendations() -> None:
    matched = [
        MatchedPriorArt(
            evidence_id="ev-1",
            title="Prior Work A",
            source_domain=SourceDomain.GITHUB,
            canonical_url="https://github.com/org/repo-a",
            canonical_identifier="org/repo-a",
            summary="An existing implementation.",
            similarity_score=82,
            overlap_reason="Direct overlap on automated code diff inspection.",
        ),
        MatchedPriorArt(
            evidence_id="ev-2",
            title="Thesis B",
            source_domain=SourceDomain.GOOGLE_SCHOLAR,
            canonical_url="https://openalex.org/W12345",
            canonical_identifier="OpenAlex:W12345",
            summary="A student thesis studying automated security reviews.",
            similarity_score=65,
            overlap_reason="Shares static analysis ruleset methodology.",
        ),
    ]
    verdict = ValidationVerdict(
        overall_similarity_percentage=76,
        viability_novelty_rating=6,
        verdict=VerdictClassification.ALREADY_SOLVED,
        verdict_rationale="Existing open-source tools and theses already cover the core workflow.",
        matched_items=matched,
        recommendations=_make_recommendations(),
        judge_synthesis="Proponent highlights feasibility while Opponent proves high saturation.",
    )
    payload = verdict.model_dump(by_alias=True)
    assert payload["overallSimilarityPercentage"] == 76
    assert len(payload["recommendations"]) == 10

    # Reject rating > 10
    with pytest.raises(ValidationError):
        ValidationVerdict(
            overall_similarity_percentage=50,
            viability_novelty_rating=11,
            verdict=VerdictClassification.UNSOLVED,
            verdict_rationale="Valid rationale exceeding thirty characters here.",
            matched_items=matched,
            recommendations=_make_recommendations(),
            judge_synthesis="Valid synthesis exceeding thirty characters here.",
        )

    # Reject fewer than 10 recommendations
    with pytest.raises(ValidationError):
        ValidationVerdict(
            overall_similarity_percentage=50,
            viability_novelty_rating=7,
            verdict=VerdictClassification.UNSOLVED,
            verdict_rationale="Valid rationale exceeding thirty characters here.",
            matched_items=matched,
            recommendations=_make_recommendations()[:3],
            judge_synthesis="Valid synthesis exceeding thirty characters here.",
        )

    # Reject strict type coercion (string instead of int)
    with pytest.raises(ValidationError):
        ProponentArgument(
            thesis="Strong technical feasibility backed by open APIs.",
            supporting_points=["Point 1", "Point 2"],
            feasibility_highlights=[123],  # type: ignore[list-item]
        )

    with pytest.raises(ValidationError):
        OpponentArgument(
            thesis="Saturated market with duplicate tools.",
            flaws_and_risks=["Flaw 1", "Flaw 2"],
            saturation_signals=["Signal 1"],
            duplicate_projects=[],
            rebuttal_to_proponent="Too short",
        )

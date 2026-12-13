"""API contract tests: unified APIErrorResponse, Idempotency-Key, and pagination."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.main import create_app
from app.schemas.common import SourceDomain, VerdictClassification
from app.schemas.retrieval import RetrievedEvidenceItem
from app.schemas.validation import (
    ActionableRecommendation,
    OpponentArgument,
    ProponentArgument,
)


class _StubLLM:
    async def generate_structured(self, *, system_prompt, user_prompt, output_schema):  # type: ignore[no-untyped-def]
        name = output_schema.__name__
        if name == "ProponentArgument":
            return ProponentArgument(
                thesis="Feasible build with clear developer value and fast MVP path.",
                supporting_points=["Uses public AST parsers", "Clear CI integration hook"],
                feasibility_highlights=["Buildable in 48 hours"],
                cited_evidence_ids=["ev-github-1"],
            )
        if name == "OpponentArgument":
            return OpponentArgument(
                thesis="Crowded space with multiple mature open-source alternatives.",
                flaws_and_risks=["High false-positive rate", "Commodity LLM wrapper risk"],
                saturation_signals=["Over 50 active GitHub repositories"],
                duplicate_projects=["org/existing-tool"],
                rebuttal_to_proponent=(
                    "While fast to build, incumbent bots already own PR workflows."
                ),
                cited_evidence_ids=["ev-github-1"],
            )
        if name == "JudgeInterventionDraft":
            from app.schemas.debate import JudgeInterventionDraft

            return JudgeInterventionDraft(
                biggest_disagreement="Whether CI false-positive rates block adoption.",
                questions=["How does your diff engine reduce false positives below incumbents?"],
                directed_to="BOTH",
            )
        if name == "JudgeRoundCheckDraft":
            from app.schemas.debate import JudgeRoundCheckDraft

            return JudgeRoundCheckDraft(
                has_new_evidence=False,
                rationale="Round 2 covered core arguments with no new evidence IDs.",
            )
        from app.services.debate.judge import JudgeVerdictDraft, MatchedEvidenceEvaluation

        return JudgeVerdictDraft(
            overall_similarity_percentage=72,
            viability_novelty_rating=5,
            verdict=VerdictClassification.ALREADY_SOLVED,
            verdict_rationale="Core PR scanning is already addressed by multiple mature tools.",
            matched_evaluations=[
                MatchedEvidenceEvaluation(
                    evidence_id="ev-github-1",
                    similarity_score=85,
                    overlap_reason="Direct overlap on automated PR review.",
                )
            ],
            recommendations=[
                ActionableRecommendation(
                    rank=i,
                    title=f"Unique Angle {i}",
                    action=(
                        "Differentiate by adding domain-specific compliance "
                        f"verification step {i}."
                    ),
                    differentiation_impact=(
                        f"Targets underserved regulated engineering teams ({i})."
                    ),
                )
                for i in range(1, 11)
            ],
            judge_synthesis=(
                "Combining Proponent speed with Opponent saturation "
                "reveals niche pivot need."
            ),
        )


def _fake_connectors():
    class _FakeConnector:
        def __init__(self, domain: SourceDomain) -> None:
            self.domain = domain

        async def search(self, problem_statement: str, focus_area: str | None = None):
            if self.domain == SourceDomain.GITHUB:
                return "ai review", [
                    RetrievedEvidenceItem(
                        evidence_id="ev-github-1",
                        title="org/existing-tool",
                        source_domain=SourceDomain.GITHUB,
                        canonical_url="https://github.com/org/existing-tool",
                        canonical_identifier="org/existing-tool",
                        summary="Automated PR review bot.",
                        similarity_score=85,
                    )
                ]
            return "ai review", []

    return [_FakeConnector(d) for d in SourceDomain]


@pytest.fixture
def test_app(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("app.api.v1.validations.create_llm_client", lambda _s: _StubLLM())
    monkeypatch.setattr(
        "app.api.v1.validations.build_default_connectors", lambda _c, _s: _fake_connectors()
    )
    settings = Settings(
        llm_provider="gemini",
        gemini_api_key="test-key",  # type: ignore[arg-type]
        debate_turn_delay_seconds=0.0,
    )
    return create_app(settings=settings)


async def test_health_and_validation_error_envelope(test_app) -> None:
    async with test_app.router.lifespan_context(test_app):
        async with AsyncClient(
            transport=ASGITransport(app=test_app), base_url="http://test"
        ) as client:
            health = await client.get("/api/v1/health")
            assert health.status_code == 200
            assert health.json()["status"] == "OK"

            bad = await client.post("/api/v1/validations", json={"problemStatement": "short"})
            assert bad.status_code == 422
            body = bad.json()
            assert body["error"]["code"] == "VALIDATION_ERROR"
            assert isinstance(body["error"]["requestId"], str)

            missing = await client.get("/api/v1/validations/val_missing")
            assert missing.status_code == 404
            assert missing.json()["error"]["code"] == "VALIDATION_NOT_FOUND"


async def test_create_idempotency_and_pagination(test_app) -> None:
    async with test_app.router.lifespan_context(test_app):
        async with AsyncClient(
            transport=ASGITransport(app=test_app), base_url="http://test"
        ) as client:
            payload = {
                "problemStatement": (
                    "An AI pull request security reviewer generating verifiable inline fixes."
                )
            }
            resp = await client.post(
                "/api/v1/validations",
                json=payload,
                headers={"Idempotency-Key": "idem-key-12345"},
            )
            assert resp.status_code == 202
            vid = resp.json()["validationId"]

            # Wait briefly for background tasks to finish
            for task in list(getattr(test_app.state, "active_tasks", [])):
                await task

            # Same idempotency key + different payload -> 422
            mismatch = await client.post(
                "/api/v1/validations",
                json={
                    "problemStatement": (
                        "A totally different problem statement about drone delivery routing."
                    )
                },
                headers={"Idempotency-Key": "idem-key-12345"},
            )
            assert mismatch.status_code == 422
            assert mismatch.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"

            # Same idempotency key + same payload after completion -> replays existing validationId
            replay = await client.post(
                "/api/v1/validations",
                json=payload,
                headers={"Idempotency-Key": "idem-key-12345"},
            )
            assert replay.status_code == 202
            assert replay.json()["validationId"] == vid

            # Check completed report + pagination metadata
            report = await client.get(f"/api/v1/validations/{vid}?page=1&pageSize=10")
            assert report.status_code == 200
            data = report.json()
            assert data["status"] == "COMPLETED"
            assert len(data["verdict"]["recommendations"]) == 10
            assert data["matchedItemsPagination"]["totalItems"] == 1

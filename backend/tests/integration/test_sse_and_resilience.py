"""Integration tests for SSE streaming replay/live events and 1-of-5 failure resilience."""

import json

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.main import create_app
from app.schemas.common import AgentExecutionStatus, SourceDomain, VerdictClassification
from app.schemas.retrieval import RetrievedEvidenceItem
from app.schemas.validation import (
    ActionableRecommendation,
    OpponentArgument,
    ProponentArgument,
)


class _ResilienceStubLLM:
    async def generate_structured(self, *, system_prompt, user_prompt, output_schema):  # type: ignore[no-untyped-def]
        if output_schema.__name__ == "ProponentArgument":
            return ProponentArgument(
                thesis="Promising workflow despite partial evidence outage.",
                supporting_points=["Point 1", "Point 2"],
                feasibility_highlights=["Fast prototype"],
                cited_evidence_ids=[],
            )
        if output_schema.__name__ == "OpponentArgument":
            return OpponentArgument(
                thesis="Partial blind spots exist alongside existing tools.",
                flaws_and_risks=["Risk 1", "Risk 2"],
                saturation_signals=["Moderate overlap"],
                duplicate_projects=[],
                rebuttal_to_proponent="Fast prototypes struggle with retention.",
                cited_evidence_ids=[],
            )
        if output_schema.__name__ == "JudgeInterventionDraft":
            from app.schemas.debate import JudgeInterventionDraft

            return JudgeInterventionDraft(
                biggest_disagreement="Whether 4 healthy domains establish whitespace.",
                questions=["How does retention hold up without patent coverage?"],
                directed_to="BOTH",
            )
        if output_schema.__name__ == "JudgeRoundCheckDraft":
            from app.schemas.debate import JudgeRoundCheckDraft

            return JudgeRoundCheckDraft(
                has_new_evidence=False,
                rationale="Arguments stabilized after Round 2 rebuttals.",
            )
        from app.services.debate.judge import JudgeVerdictDraft

        return JudgeVerdictDraft(
            overall_similarity_percentage=38,
            viability_novelty_rating=8,
            verdict=VerdictClassification.UNSOLVED,
            verdict_rationale="Healthy domains show sufficient whitespace for differentiation.",
            matched_evaluations=[],
            recommendations=[
                ActionableRecommendation(
                    rank=i,
                    title=f"Action {i}",
                    action=f"Build differentiator workflow step {i} for niche engineering teams.",
                    differentiation_impact=f"Improves uniqueness score via strategy {i}.",
                )
                for i in range(1, 11)
            ],
            judge_synthesis="Synthesized available 4 domains while noting 1 unavailable domain.",
        )


def _connectors_with_one_failure():
    class _FailingPatentConnector:
        domain = SourceDomain.PATENT

        async def search(self, problem_statement: str, focus_area: str | None = None):
            raise RuntimeError("Upstream patent service 503")

    class _HealthyConnector:
        def __init__(self, domain: SourceDomain) -> None:
            self.domain = domain

        async def search(self, problem_statement: str, focus_area: str | None = None):
            return "test query", [
                RetrievedEvidenceItem(
                    evidence_id=f"ev-{self.domain.value.lower()}-1",
                    title=f"Item for {self.domain.value}",
                    source_domain=self.domain,
                    canonical_url=f"https://example.com/{self.domain.value.lower()}",
                    canonical_identifier=f"{self.domain.value}-1",
                    summary="Healthy match summary.",
                    similarity_score=55,
                )
            ]

    return [
        _FailingPatentConnector() if d == SourceDomain.PATENT else _HealthyConnector(d)
        for d in SourceDomain
    ]


async def test_sse_stream_and_partial_failure_resilience(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.api.v1.validations.create_llm_client", lambda _s: _ResilienceStubLLM()
    )
    monkeypatch.setattr(
        "app.api.v1.validations.build_default_connectors",
        lambda _c, _s: _connectors_with_one_failure(),
    )
    test_app = create_app(
        Settings(
            llm_provider="gemini",
            gemini_api_key="test-key",  # type: ignore[arg-type]
            debate_turn_delay_seconds=0.0,
        )
    )

    async with test_app.router.lifespan_context(test_app):
        async with AsyncClient(
            transport=ASGITransport(app=test_app), base_url="http://test"
        ) as client:
            create_resp = await client.post(
                "/api/v1/validations",
                json={
                    "problemStatement": (
                        "A climate-aware routing assistant for campus shuttle buses."
                    )
                },
            )
            assert create_resp.status_code == 202
            vid = create_resp.json()["validationId"]

            for task in list(getattr(test_app.state, "active_tasks", [])):
                await task

            # Verify partial failure flag on report
            report_resp = await client.get(f"/api/v1/validations/{vid}")
            assert report_resp.status_code == 200
            report = report_resp.json()
            assert report["status"] == "COMPLETED"
            assert report["retrieval"]["hasPartialFailures"] is True
            assert report["retrieval"]["failedDomains"] == ["PATENT"]
            patent_summary = next(
                a for a in report["retrieval"]["agents"] if a["sourceDomain"] == "PATENT"
            )
            assert patent_summary["status"] == AgentExecutionStatus.FAILED.value

            # Verify SSE replay stream contains all stage events through VALIDATION_COMPLETED
            sse_resp = await client.get(f"/api/v1/validations/{vid}/events")
            assert sse_resp.status_code == 200
            events = [
                json.loads(line.removeprefix("data: "))
                for line in sse_resp.text.splitlines()
                if line.startswith("data: ")
            ]
            event_types = [e["type"] for e in events]
            assert "RUN_QUEUED" in event_types
            assert "SWARM_STARTED" in event_types
            assert event_types.count("AGENT_COMPLETED") == 5
            assert "DEBATE_STAGE_STARTED" in event_types
            assert "DEBATE_TURN_COMPLETED" in event_types
            assert len(report["rounds"]) >= 5
            assert event_types[-1] == "VALIDATION_COMPLETED"

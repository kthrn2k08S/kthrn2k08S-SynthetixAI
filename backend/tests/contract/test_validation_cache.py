"""Contract tests for SHA-256 normalized problemStatement ValidationReport caching."""

import json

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


def _make_stub_app(monkeypatch: pytest.MonkeyPatch, *, fail_llm: bool = False):
    counters = {"llm": 0, "retrieval": 0}

    class _CountingLLM:
        async def generate_structured(self, *, system_prompt, user_prompt, output_schema):
            counters["llm"] += 1
            if fail_llm:
                raise RuntimeError("Upstream 503 outage")
            if output_schema.__name__ == "ProponentArgument":
                return ProponentArgument(
                    thesis="Feasible build with strong developer value.",
                    supporting_points=["Point 1", "Point 2"],
                    feasibility_highlights=["Fast prototype"],
                    cited_evidence_ids=["ev-github-1"],
                )
            if output_schema.__name__ == "OpponentArgument":
                return OpponentArgument(
                    thesis="Competitive market with prior open-source repositories.",
                    flaws_and_risks=["Saturation", "Distribution hurdle"],
                    saturation_signals=["Multiple similar repos"],
                    duplicate_projects=["org/tool"],
                    rebuttal_to_proponent="Incumbents already offer GitHub integration.",
                    cited_evidence_ids=["ev-github-1"],
                )
            if output_schema.__name__ == "JudgeInterventionDraft":
                from app.schemas.debate import JudgeInterventionDraft

                return JudgeInterventionDraft(
                    biggest_disagreement="Whether static analysis integration differentiates.",
                    questions=["What metric proves lower alert fatigue than incumbents?"],
                    directed_to="BOTH",
                )
            if output_schema.__name__ == "JudgeRoundCheckDraft":
                from app.schemas.debate import JudgeRoundCheckDraft

                return JudgeRoundCheckDraft(
                    has_new_evidence=False,
                    rationale="No new evidence introduced in Round 2.",
                )
            from app.services.debate.judge import JudgeVerdictDraft, MatchedEvidenceEvaluation

            return JudgeVerdictDraft(
                overall_similarity_percentage=58,
                viability_novelty_rating=7,
                verdict=VerdictClassification.UNSOLVED,
                verdict_rationale=(
                    "Meaningful differentiation opportunity remains in automated verification."
                ),
                matched_evaluations=[
                    MatchedEvidenceEvaluation(
                        evidence_id="ev-github-1",
                        similarity_score=70,
                        overlap_reason="Partial overlap on PR scanning.",
                    )
                ],
                recommendations=[
                    ActionableRecommendation(
                        rank=i,
                        title=f"Move {i}",
                        action=f"Execute differentiation milestone {i} targeting security teams.",
                        differentiation_impact=f"Increases uniqueness via step {i}.",
                    )
                    for i in range(1, 11)
                ],
                judge_synthesis="Balanced synthesis justifying niche execution.",
            )

    def _counting_connectors():
        class _Connector:
            def __init__(self, domain: SourceDomain) -> None:
                self.domain = domain

            async def search(self, problem_statement: str, focus_area: str | None = None):
                counters["retrieval"] += 1
                if self.domain == SourceDomain.GITHUB:
                    return "pr security", [
                        RetrievedEvidenceItem(
                            evidence_id="ev-github-1",
                            title="org/tool",
                            source_domain=SourceDomain.GITHUB,
                            canonical_url="https://github.com/org/tool",
                            canonical_identifier="org/tool",
                            summary="PR tool",
                            similarity_score=70,
                        )
                    ]
                return "pr security", []

        return [_Connector(d) for d in SourceDomain]

    monkeypatch.setattr("app.api.v1.validations.create_llm_client", lambda _s: _CountingLLM())
    monkeypatch.setattr(
        "app.api.v1.validations.build_default_connectors", lambda _c, _s: _counting_connectors()
    )
    app = create_app(
        Settings(
            llm_provider="gemini",
            gemini_api_key="test-key",  # type: ignore[arg-type]
            debate_turn_delay_seconds=0.0,
        )
    )
    return app, counters


async def test_repeat_normalized_problem_statement_hits_cache_with_zero_tokens(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app, counters = _make_stub_app(monkeypatch)
    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            first = await client.post(
                "/api/v1/validations",
                json={
                    "problemStatement": (
                        "An AI pull request security reviewer generating patch diffs."
                    )
                },
                headers={"Idempotency-Key": "first-run-key-001"},
            )
            assert first.status_code == 202
            first_id = first.json()["validationId"]

            for task in list(getattr(app.state, "active_tasks", [])):
                await task

            first_counts = dict(counters)
            assert first_counts["llm"] >= 3
            assert first_counts["retrieval"] == 5

            # Repeat query with extra spaces + mixed case + different Idempotency-Key
            second = await client.post(
                "/api/v1/validations",
                json={
                    "problemStatement": (
                        "   AN  ai  PULL   Request Security Reviewer Generating Patch Diffs.  "
                    )
                },
                headers={"Idempotency-Key": "second-run-key-002"},
            )
            assert second.status_code == 202
            second_data = second.json()
            assert second_data["status"] == "COMPLETED"
            second_id = second_data["validationId"]
            assert second_id != first_id

            # Zero additional LLM or retrieval calls consumed
            assert counters == first_counts

            # Verify cached GET report and SSE replay work identically
            report = await client.get(f"/api/v1/validations/{second_id}")
            assert report.status_code == 200
            assert report.json()["status"] == "COMPLETED"
            assert len(report.json()["verdict"]["recommendations"]) == 10

            sse = await client.get(f"/api/v1/validations/{second_id}/events")
            assert sse.status_code == 200
            events = [
                json.loads(line.removeprefix("data: "))
                for line in sse.text.splitlines()
                if line.startswith("data: ")
            ]
            assert events[-1]["type"] == "VALIDATION_COMPLETED"


async def test_failed_validation_is_not_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    app, counters = _make_stub_app(monkeypatch, fail_llm=True)
    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            payload = {"problemStatement": "Automated smart campus shuttle routing assistant."}
            r1 = await client.post("/api/v1/validations", json=payload)
            assert r1.status_code == 202
            for task in list(getattr(app.state, "active_tasks", [])):
                await task

            rep1 = await client.get(f"/api/v1/validations/{r1.json()['validationId']}")
            assert rep1.json()["status"] == "FAILED"
            calls_after_first = dict(counters)

            # Submitting again must NOT hit cache; it retries the pipeline
            r2 = await client.post("/api/v1/validations", json=payload)
            assert r2.status_code == 202
            for task in list(getattr(app.state, "active_tasks", [])):
                await task
            assert counters["llm"] > calls_after_first["llm"]

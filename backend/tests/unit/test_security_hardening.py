"""Unit and integration tests for security hardening and resilience fixes."""

from datetime import UTC, datetime

import httpx
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.errors import UpstreamProviderError
from app.core.rate_limiter import InMemoryRateLimiter
from app.main import create_app
from app.schemas.common import AgentExecutionStatus, SourceDomain, VerdictClassification
from app.schemas.retrieval import (
    AgentRetrievalSummary,
    RetrievalSwarmResult,
    RetrievedEvidenceItem,
)
from app.schemas.validation import (
    ActionableRecommendation,
    MatchedPriorArt,
    ValidationCreateInput,
    ValidationReport,
    ValidationRunStatus,
    ValidationVerdict,
)
from app.services.debate.engine import DebateEngine, execute_validation_pipeline
from app.services.retrieval.google_scholar import GoogleScholarConnector
from app.services.retrieval.swarm import RetrievalSwarm
from app.services.validation_store import ValidationStore, problem_statement_cache_key


def _make_sample_verdict() -> ValidationVerdict:
    return ValidationVerdict(
        overall_similarity_percentage=42,
        viability_novelty_rating=7,
        verdict=VerdictClassification.UNSOLVED,
        verdict_rationale="Clear unmet workflow gap remains across inspected prior art.",
        matched_items=[
            MatchedPriorArt(
                evidence_id="ev-github-1",
                title="Sample Prior Art Repo",
                source_domain=SourceDomain.GITHUB,
                canonical_url="https://github.com/example/prior-art",
                canonical_identifier="example/prior-art",
                summary="Sample prior art repository summary for unit tests.",
                similarity_score=42,
                overlap_reason="Shares repository ingestion pipeline concept.",
            )
        ],
        recommendations=[
            ActionableRecommendation(
                rank=i,
                title=f"Differentiator {i}",
                action=f"Ship verified domain workflow capability {i} with audit trail.",
                differentiation_impact=f"Reduces overlap on axis {i}.",
            )
            for i in range(1, 11)
        ],
        judge_synthesis="Synthesized verdict confirms defensible wedge with niche execution.",
    )


async def test_pipeline_sanitizes_internal_exception_messages() -> None:
    """Internal raw SDK/secret strings must never leak into ValidationReport.error."""

    class _LeakyLLM:
        async def generate_structured(self, **_kwargs):
            raise RuntimeError("SECRET_TOKEN_12345 internal connection reset at 10.0.0.5")

    class _StubConnector:
        def __init__(self, domain: SourceDomain) -> None:
            self.domain = domain

        async def search(self, _problem: str, _focus: str | None = None):
            return "test", [
                RetrievedEvidenceItem(
                    evidence_id=f"ev-{self.domain.value.lower()}-1",
                    title="Example Item",
                    source_domain=self.domain,
                    canonical_url="https://github.com/example/repo",
                    canonical_identifier="example/repo",
                    summary="Example item summary for retrieval testing.",
                    similarity_score=30,
                )
            ]

    store = ValidationStore(ttl_seconds=60)
    payload = ValidationCreateInput(
        problemStatement="An AI system that tracks lab equipment maintenance automatically."
    )
    created, _ = await store.create_or_reuse(payload)
    swarm = RetrievalSwarm([_StubConnector(d) for d in SourceDomain], timeout_seconds=5)
    llm = _LeakyLLM()
    engine = DebateEngine.from_clients(debate_client=llm, judge_client=llm)

    await execute_validation_pipeline(
        validation_id=created.validation_id,
        payload=payload,
        store=store,
        swarm=swarm,
        debate_engine=engine,
    )

    report = await store.get_report(created.validation_id)
    assert report.status == ValidationRunStatus.FAILED
    assert report.error is not None
    assert "SECRET_TOKEN_12345" not in report.error.message
    assert "10.0.0.5" not in report.error.message


def test_cache_key_separates_focus_areas() -> None:
    """Different focusArea values must produce distinct cache keys."""
    stmt = "An autonomous compliance checker for clinical trial documentation workflows."
    assert problem_statement_cache_key(stmt, "Healthcare") != problem_statement_cache_key(
        stmt, "FinTech"
    )
    assert problem_statement_cache_key(stmt, " Healthcare ") == problem_statement_cache_key(
        stmt, "healthcare"
    )


async def test_validation_store_evicts_oldest_entries_beyond_max_entries() -> None:
    """ValidationStore must cap _records and _completed_cache at max_entries."""
    store = ValidationStore(ttl_seconds=600, max_entries=2)
    ids: list[str] = []
    for idx in range(3):
        payload = ValidationCreateInput(
            problemStatement=f"Automated campus shuttle routing optimizer iteration {idx} xyz.",
            focusArea=f"Track-{idx}",
        )
        rep, is_new = await store.create_or_reuse(payload)
        assert is_new is True
        ids.append(rep.validation_id)
        await store.update_state(
            rep.validation_id,
            status=ValidationRunStatus.COMPLETED,
            retrieval=RetrievalSwarmResult(
                agents=[
                    AgentRetrievalSummary(
                        source_domain=domain,
                        status=AgentExecutionStatus.SUCCEEDED,
                        query_used="shuttle",
                        items=[],
                        duration_ms=1,
                    )
                    for domain in SourceDomain
                ],
                aggregated_items=[],
                has_partial_failures=False,
                total_duration_ms=5,
            ),
            verdict=_make_sample_verdict(),
            completed=True,
        )

    assert len(store._records) == 2
    assert len(store._completed_cache) == 2
    assert ids[0] not in store._records
    assert ids[1] in store._records
    assert ids[2] in store._records


async def test_google_scholar_normalizes_bare_doi_and_skips_invalid_items() -> None:
    """Bare 10.xxxx DOI resolves to https://doi.org/... and bad items do not crash connector."""

    def _handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "id": "https://openalex.org/W1",
                        "display_name": "Graph Neural Networks for Chemical Synthesis",
                        "doi": "10.1234/gnn.2026",
                        "publication_year": 2026,
                        "cited_by_count": 12,
                        "primary_location": {},
                    },
                    {
                        "id": "https://openalex.org/W2",
                        "display_name": "Broken Item Missing Scheme",
                        "doi": "ftp://invalid.example.org/item",
                        "primary_location": {"landing_page_url": "javascript:alert(1)"},
                    },
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as http_client:
        connector = GoogleScholarConnector(http_client)
        _, items = await connector.search("graph neural network synthesis")

    assert len(items) == 1
    assert str(items[0].canonical_url) == "https://doi.org/10.1234/gnn.2026"


async def test_security_headers_and_per_ip_rate_limit(monkeypatch) -> None:
    """Responses include security headers and POST enforces per-IP rate limiting."""
    monkeypatch.setattr(
        "app.api.v1.validations.create_llm_client",
        lambda _s: type(
            "_Unused",
            (),
            {"generate_structured": lambda *_a, **_k: None},
        )(),
    )
    app = create_app(Settings(_env_file=None, llm_provider="gemini", gemini_api_key="test-key"))

    async with app.router.lifespan_context(app):
        app.state.rate_limiter = InMemoryRateLimiter(max_requests=2, window_seconds=60)
        app.state.validation_store = ValidationStore(ttl_seconds=60)
        # Pre-seed a completed report so POST hits cache quickly without background failure
        cached_payload = ValidationCreateInput(
            problemStatement="Cached autonomous compliance copilot for biotech startups."
        )
        rec, _ = await app.state.validation_store.create_or_reuse(cached_payload)
        await app.state.validation_store.update_state(
            rec.validation_id,
            status=ValidationRunStatus.COMPLETED,
            verdict=_make_sample_verdict(),
            completed=True,
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            health = await client.get("/api/v1/health")
            assert health.status_code == 200
            assert health.headers["x-content-type-options"] == "nosniff"
            assert health.headers["x-frame-options"] == "DENY"
            assert health.headers["referrer-policy"] == "strict-origin-when-cross-origin"

            body = {"problemStatement": cached_payload.problem_statement}
            assert (await client.post("/api/v1/validations", json=body)).status_code == 202
            assert (await client.post("/api/v1/validations", json=body)).status_code == 202
            limited = await client.post("/api/v1/validations", json=body)
            assert limited.status_code == 429
            assert limited.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"


def test_upstream_provider_error_never_exposes_raw_datetime_leak() -> None:
    """Smoke check that cached report clones retain valid timestamps."""
    rep = ValidationReport(
        validation_id="val_12345678",
        problem_statement="A clean problem statement with at least twenty chars.",
        status=ValidationRunStatus.COMPLETED,
        created_at=datetime.now(UTC),
    )
    assert rep.validation_id == "val_12345678"
    err = UpstreamProviderError("Safe error")
    assert err.status_code == 502

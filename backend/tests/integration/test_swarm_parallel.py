"""Integration test proving all 5 retrieval agents run concurrently via asyncio."""

import asyncio
import time

from app.core.config import Settings
from app.schemas.common import AgentExecutionStatus, SourceDomain
from app.schemas.retrieval import RetrievedEvidenceItem
from app.services.retrieval.swarm import RetrievalSwarm


class _DelayedConnector:
    def __init__(self, domain: SourceDomain, delay: float) -> None:
        self.domain = domain
        self._delay = delay

    async def search(
        self, problem_statement: str, focus_area: str | None = None
    ) -> tuple[str, list[RetrievedEvidenceItem]]:
        await asyncio.sleep(self._delay)
        return "test query", [
            RetrievedEvidenceItem(
                evidence_id=f"ev-{self.domain.value.lower()}-1",
                title=f"Match from {self.domain.value}",
                source_domain=self.domain,
                canonical_url=f"https://example.com/{self.domain.value.lower()}",
                canonical_identifier=f"{self.domain.value}-1",
                summary="Mocked concurrent retrieval result.",
                similarity_score=70,
            )
        ]


async def test_five_retrieval_agents_run_in_parallel() -> None:
    connectors = [_DelayedConnector(domain, 0.15) for domain in SourceDomain]
    swarm = RetrievalSwarm(connectors, timeout_seconds=2.0)

    start = time.perf_counter()
    result = await swarm.run("Automated multi-agent compliance auditor for student hackathons")
    elapsed = time.perf_counter() - start

    # Sequential would be >= 0.75s; parallel should finish comfortably under 0.45s
    assert elapsed < 0.45
    assert len(result.agents) == 5
    assert {a.source_domain for a in result.agents} == set(SourceDomain)
    assert len(result.aggregated_items) == 5
    assert not result.has_partial_failures


async def test_retrieval_timeout_settings_and_single_timeout_retry() -> None:
    """Default retrieval timeout is 60s and swarm retries once on TimeoutError."""
    assert Settings(_env_file=None).retrieval_timeout_seconds == 60.0
    assert (
        Settings(_env_file=None, retrieval_timeout_seconds=120.0).retrieval_timeout_seconds == 120.0
    )

    class _FlakyTimeoutConnector:
        def __init__(self, domain: SourceDomain, fail_attempts: int) -> None:
            self.domain = domain
            self._fail_attempts = fail_attempts
            self.calls = 0

        async def search(
            self, problem_statement: str, focus_area: str | None = None
        ) -> tuple[str, list[RetrievedEvidenceItem]]:
            self.calls += 1
            if self.calls <= self._fail_attempts:
                await asyncio.sleep(0.15)
            return "retry query", [
                RetrievedEvidenceItem(
                    evidence_id=f"ev-{self.domain.value.lower()}-retry",
                    title=f"Recovered {self.domain.value}",
                    source_domain=self.domain,
                    canonical_url=f"https://example.com/{self.domain.value.lower()}",
                    canonical_identifier=f"{self.domain.value}-retry",
                    summary="Recovered on second attempt.",
                    similarity_score=65,
                )
            ]

    connectors: list[object] = []
    patent_conn = _FlakyTimeoutConnector(SourceDomain.PATENT, fail_attempts=1)
    market_conn = _FlakyTimeoutConnector(SourceDomain.MARKET_NEWS, fail_attempts=2)
    for domain in SourceDomain:
        if domain == SourceDomain.PATENT:
            connectors.append(patent_conn)
        elif domain == SourceDomain.MARKET_NEWS:
            connectors.append(market_conn)
        else:
            connectors.append(_DelayedConnector(domain, 0.01))

    swarm = RetrievalSwarm(connectors, timeout_seconds=0.05)  # type: ignore[arg-type]
    result = await swarm.run("Automated multi-agent compliance auditor for student hackathons")

    by_domain = {a.source_domain: a for a in result.agents}
    assert patent_conn.calls == 2
    assert by_domain[SourceDomain.PATENT].status == AgentExecutionStatus.SUCCEEDED
    assert market_conn.calls == 2
    assert by_domain[SourceDomain.MARKET_NEWS].status == AgentExecutionStatus.TIMED_OUT
    assert result.has_partial_failures
    assert result.failed_domains == [SourceDomain.MARKET_NEWS]

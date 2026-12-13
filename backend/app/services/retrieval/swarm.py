"""5-agent async parallel Retrieval Swarm orchestrator with timeout & error isolation."""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

import httpx

from app.schemas.common import AgentExecutionStatus, SourceDomain

if TYPE_CHECKING:
    from app.core.config import Settings
from app.schemas.events import AgentCompletedEvent, AgentStartedEvent, SwarmStartedEvent
from app.schemas.retrieval import (
    AgentRetrievalSummary,
    RetrievalSwarmResult,
    RetrievedEvidenceItem,
)
from app.services.retrieval.academic import AcademicConnector
from app.services.retrieval.base import RetrievalConnector, extract_search_query
from app.services.retrieval.github import GitHubConnector
from app.services.retrieval.google_scholar import GoogleScholarConnector
from app.services.retrieval.market_news import MarketNewsConnector
from app.services.retrieval.patent import PatentConnector

logger = logging.getLogger(__name__)
EventPublisher = Callable[[object], Awaitable[None]]


def build_default_connectors(
    http_client: httpx.AsyncClient,
    settings: "Settings",
) -> list[RetrievalConnector]:
    """Build all 5 configured retrieval connectors from environment settings."""
    return [
        GitHubConnector(
            http_client=http_client,
            token=settings.github_token.get_secret_value() if settings.github_token else None,
        ),
        AcademicConnector(
            http_client=http_client,
            semantic_scholar_api_key=(
                settings.semantic_scholar_api_key.get_secret_value()
                if settings.semantic_scholar_api_key
                else None
            ),
        ),
        GoogleScholarConnector(
            http_client=http_client,
            openalex_email=settings.openalex_email,
            serper_api_key=(
                settings.serper_api_key.get_secret_value() if settings.serper_api_key else None
            ),
            tavily_api_key=(
                settings.tavily_api_key.get_secret_value() if settings.tavily_api_key else None
            ),
        ),
        PatentConnector(
            http_client=http_client,
            patentsview_api_key=(
                settings.patentsview_api_key.get_secret_value()
                if settings.patentsview_api_key
                else None
            ),
        ),
        MarketNewsConnector(
            http_client=http_client,
            tavily_api_key=(
                settings.tavily_api_key.get_secret_value() if settings.tavily_api_key else None
            ),
        ),
    ]


class RetrievalSwarm:
    """Executes all 5 retrieval connectors concurrently via asyncio.gather."""

    def __init__(
        self,
        connectors: list[RetrievalConnector],
        *,
        timeout_seconds: float = 60.0,
    ) -> None:
        self._connectors = connectors
        self._timeout_seconds = timeout_seconds

    async def _run_connector(
        self,
        connector: RetrievalConnector,
        problem_statement: str,
        focus_area: str | None,
        emit: EventPublisher | None,
    ) -> AgentRetrievalSummary:
        default_query = extract_search_query(problem_statement, focus_area)
        if emit:
            await emit(AgentStartedEvent(domain=connector.domain, query_used=default_query))

        started = time.perf_counter()
        max_attempts = 2
        summary: AgentRetrievalSummary | None = None

        for attempt in range(1, max_attempts + 1):
            attempt_started = time.perf_counter()
            try:
                query_used, items = await asyncio.wait_for(
                    connector.search(problem_statement, focus_area),
                    timeout=self._timeout_seconds,
                )
                duration_ms = int((time.perf_counter() - started) * 1000)
                status = AgentExecutionStatus.SUCCEEDED if items else AgentExecutionStatus.EMPTY
                logger.info(
                    "Retrieval connector %s completed (%s, %d items) in %dms (attempt %d/%d).",
                    connector.domain.value,
                    status.value,
                    len(items[:8]),
                    duration_ms,
                    attempt,
                    max_attempts,
                )
                summary = AgentRetrievalSummary(
                    source_domain=connector.domain,
                    status=status,
                    query_used=query_used or default_query,
                    items=items[:8],
                    duration_ms=duration_ms,
                )
                break
            except (TimeoutError, httpx.TimeoutException):
                attempt_ms = int((time.perf_counter() - attempt_started) * 1000)
                if attempt < max_attempts:
                    logger.warning(
                        "Retrieval connector %s timed out on attempt %d/%d after %dms; retrying.",
                        connector.domain.value,
                        attempt,
                        max_attempts,
                        attempt_ms,
                    )
                    continue
                duration_ms = int((time.perf_counter() - started) * 1000)
                logger.warning(
                    "Retrieval connector %s timed out after %d attempts (%dms total elapsed).",
                    connector.domain.value,
                    max_attempts,
                    duration_ms,
                )
                summary = AgentRetrievalSummary(
                    source_domain=connector.domain,
                    status=AgentExecutionStatus.TIMED_OUT,
                    query_used=default_query,
                    items=[],
                    duration_ms=duration_ms,
                    error_message=(
                        f"{connector.domain.value} search timed out "
                        f"after {self._timeout_seconds:.0f}s."
                    ),
                )
            except Exception as exc:
                duration_ms = int((time.perf_counter() - started) * 1000)
                logger.warning(
                    "Retrieval connector %s failed with %s after %dms.",
                    connector.domain.value,
                    type(exc).__name__,
                    duration_ms,
                )
                summary = AgentRetrievalSummary(
                    source_domain=connector.domain,
                    status=AgentExecutionStatus.FAILED,
                    query_used=default_query,
                    items=[],
                    duration_ms=duration_ms,
                    error_message=(
                        f"{connector.domain.value} source unavailable: {type(exc).__name__}."
                    ),
                )
                break

        assert summary is not None

        if emit:
            highlight = summary.items[0].title if summary.items else None
            await emit(
                AgentCompletedEvent(
                    domain=summary.source_domain,
                    status=summary.status,
                    match_count=len(summary.items),
                    duration_ms=summary.duration_ms,
                    highlight_title=highlight,
                    error_message=summary.error_message,
                )
            )
        return summary

    async def run(
        self,
        problem_statement: str,
        focus_area: str | None = None,
        *,
        emit: EventPublisher | None = None,
    ) -> RetrievalSwarmResult:
        """Run all 5 retrieval connectors concurrently and aggregate sorted unique items."""
        if emit:
            await emit(SwarmStartedEvent(domains=[c.domain for c in self._connectors]))

        started = time.perf_counter()
        summaries = list(
            await asyncio.gather(
                *(
                    self._run_connector(c, problem_statement, focus_area, emit)
                    for c in self._connectors
                )
            )
        )
        total_duration_ms = int((time.perf_counter() - started) * 1000)

        deduped: list[RetrievedEvidenceItem] = []
        seen_keys: set[str] = set()
        for summary in summaries:
            for item in summary.items:
                dedupe_key = str(item.canonical_url).rstrip("/").lower()
                if dedupe_key in seen_keys:
                    continue
                seen_keys.add(dedupe_key)
                deduped.append(item)

        deduped.sort(key=lambda item: item.similarity_score, reverse=True)
        failed_domains: list[SourceDomain] = [
            s.source_domain
            for s in summaries
            if s.status in (AgentExecutionStatus.FAILED, AgentExecutionStatus.TIMED_OUT)
        ]

        return RetrievalSwarmResult(
            agents=summaries,
            aggregated_items=deduped,
            has_partial_failures=bool(failed_domains),
            failed_domains=failed_domains,
            total_duration_ms=total_duration_ms,
        )

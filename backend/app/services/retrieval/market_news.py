"""Market/News Agent connector (Tavily with free DuckDuckGo + HN Algolia fallback)."""

import asyncio
import logging

import httpx
from pydantic import ValidationError

from app.schemas.common import SourceDomain
from app.schemas.retrieval import RetrievedEvidenceItem
from app.services.retrieval.base import (
    compute_lexical_similarity,
    extract_search_query,
    normalize_external_url,
    sanitize_text,
)

logger = logging.getLogger(__name__)


def _ddgs_market_search(query: str) -> list[dict[str, str]]:
    from ddgs import DDGS

    with DDGS() as ddgs:
        results = [r for r in ddgs.text(f"{query} startup", max_results=5) if isinstance(r, dict)]
        if results:
            return results
        broad = [r for r in ddgs.text(query, max_results=5) if isinstance(r, dict)]
        return broad


class MarketNewsConnector:
    """Searches tech news, startups, and hackathon winners."""

    domain = SourceDomain.MARKET_NEWS
    _TAVILY_URL = "https://api.tavily.com/search"
    _HN_URL = "https://hn.algolia.com/api/v1/search"

    def __init__(
        self,
        http_client: httpx.AsyncClient,
        tavily_api_key: str | None = None,
    ) -> None:
        self._client = http_client
        self._tavily_key = tavily_api_key

    async def _search_tavily(self, query: str) -> list[RetrievedEvidenceItem]:
        assert self._tavily_key is not None
        response = await self._client.post(
            self._TAVILY_URL,
            json={
                "api_key": self._tavily_key,
                "query": f"{query} startup OR hackathon winner OR product launch",
                "search_depth": "basic",
                "max_results": 8,
            },
        )
        response.raise_for_status()
        payload = response.json()
        raw_results = payload.get("results") if isinstance(payload, dict) else []
        if not isinstance(raw_results, list):
            return []

        items: list[RetrievedEvidenceItem] = []
        for idx, row in enumerate(raw_results[:8], start=1):
            if not isinstance(row, dict):
                continue
            url = row.get("url")
            raw_title = row.get("title")
            if not isinstance(url, str) or not isinstance(raw_title, str):
                continue
            normalized_url = normalize_external_url(url)
            title = sanitize_text(raw_title, max_length=280)
            summary = sanitize_text(row.get("content"), max_length=750)
            try:
                items.append(
                    RetrievedEvidenceItem(
                        evidence_id=f"ev-market-{idx}",
                        title=title,
                        source_domain=SourceDomain.MARKET_NEWS,
                        canonical_url=normalized_url,
                        canonical_identifier=f"Web-{idx}",
                        summary=summary,
                        similarity_score=compute_lexical_similarity(query, title, summary),
                        metadata={"provider": "Tavily"},
                    )
                )
            except ValidationError as exc:
                logger.warning("Skipping invalid Tavily market item (%s): %s", url, exc)
        return items

    async def _fetch_hn_hits(self, query: str) -> list[object]:
        response = await self._client.get(
            self._HN_URL,
            params={"query": query, "tags": "story", "hitsPerPage": 5},
        )
        response.raise_for_status()
        payload = response.json()
        hits = payload.get("hits") if isinstance(payload, dict) else []
        return hits if isinstance(hits, list) else []

    async def _search_hn_algolia(
        self,
        query: str,
        *,
        fallback_query: str | None = None,
        score_query: str | None = None,
    ) -> list[RetrievedEvidenceItem]:
        hits = await self._fetch_hn_hits(query)
        if not hits and fallback_query and fallback_query != query:
            hits = await self._fetch_hn_hits(fallback_query)
        similarity_ref = score_query or query

        items: list[RetrievedEvidenceItem] = []
        for idx, hit in enumerate(hits[:5], start=1):
            if not isinstance(hit, dict):
                continue
            raw_title = hit.get("title")
            object_id = hit.get("objectID")
            url = hit.get("url") or (
                f"https://news.ycombinator.com/item?id={object_id}" if object_id else None
            )
            if not isinstance(raw_title, str) or not isinstance(url, str):
                continue
            normalized_url = normalize_external_url(url)
            title = sanitize_text(raw_title, max_length=280)
            summary = sanitize_text(
                hit.get("story_text"),
                max_length=750,
                fallback=(
                    f"Hacker News discussion ({int(hit.get('points') or 0)} points): {title}."
                ),
            )
            created_at = hit.get("created_at")
            try:
                items.append(
                    RetrievedEvidenceItem(
                        evidence_id=f"ev-hn-{idx}",
                        title=title,
                        source_domain=SourceDomain.MARKET_NEWS,
                        canonical_url=normalized_url,
                        canonical_identifier=f"HN:{object_id or idx}",
                        summary=summary,
                        similarity_score=compute_lexical_similarity(similarity_ref, title, summary),
                        published_or_updated_at=str(created_at)[:10] if created_at else None,
                        metadata={
                            "provider": "Hacker News",
                            "points": int(hit.get("points") or 0),
                        },
                    )
                )
            except ValidationError as exc:
                logger.warning("Skipping invalid HN market item (%s): %s", url, exc)
        return items

    async def _search_ddg_market(
        self,
        query: str,
        *,
        score_query: str | None = None,
    ) -> list[RetrievedEvidenceItem]:
        rows = await asyncio.to_thread(_ddgs_market_search, query)
        similarity_ref = score_query or query
        items: list[RetrievedEvidenceItem] = []
        for idx, row in enumerate(rows[:5], start=1):
            href = row.get("href") or row.get("link")
            raw_title = row.get("title")
            if not isinstance(href, str) or not isinstance(raw_title, str):
                continue
            normalized_url = normalize_external_url(href)
            title = sanitize_text(raw_title, max_length=280)
            summary = sanitize_text(row.get("body") or row.get("snippet"), max_length=750)
            try:
                items.append(
                    RetrievedEvidenceItem(
                        evidence_id=f"ev-ddg-{idx}",
                        title=title,
                        source_domain=SourceDomain.MARKET_NEWS,
                        canonical_url=normalized_url,
                        canonical_identifier=f"Market-{idx}",
                        summary=summary,
                        similarity_score=compute_lexical_similarity(similarity_ref, title, summary),
                        metadata={"provider": "DuckDuckGo"},
                    )
                )
            except ValidationError as exc:
                logger.warning("Skipping invalid DuckDuckGo market item (%s): %s", href, exc)
        return items

    async def search(
        self,
        problem_statement: str,
        focus_area: str | None = None,
    ) -> tuple[str, list[RetrievedEvidenceItem]]:
        # Keep search queries concise (2-3 terms) so HN Algolia & DuckDuckGo don't over-constrain.
        query = extract_search_query(problem_statement, focus_area, max_terms=3)
        broad_query = extract_search_query(problem_statement, None, max_terms=2)
        score_query = extract_search_query(problem_statement, focus_area)
        if self._tavily_key:
            try:
                tavily_items = await self._search_tavily(query)
                if tavily_items:
                    return query, tavily_items
            except Exception as exc:
                logger.warning(
                    "Tavily market search failed; falling back to HN/DuckDuckGo: %s",
                    exc,
                )

        hn_res, ddg_res = await asyncio.gather(
            self._search_hn_algolia(
                query,
                fallback_query=broad_query,
                score_query=score_query,
            ),
            self._search_ddg_market(broad_query or query, score_query=score_query),
            return_exceptions=True,
        )
        merged: list[RetrievedEvidenceItem] = []
        seen_urls: set[str] = set()
        errors: list[BaseException] = []
        for sub in (hn_res, ddg_res):
            if isinstance(sub, BaseException):
                errors.append(sub)
                continue
            for item in sub:
                url_key = str(item.canonical_url).rstrip("/").lower()
                if url_key in seen_urls:
                    continue
                seen_urls.add(url_key)
                merged.append(item)

        if len(errors) == 2:
            raise RuntimeError(f"Market/News sources failed: {errors[0]}")

        merged.sort(key=lambda item: item.similarity_score, reverse=True)
        return query, merged[:8]

"""Patent Agent connector (PatentsView v1 with free Google Patents DuckDuckGo fallback)."""

import asyncio
import logging
import re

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

_PATENT_NUM_RE = re.compile(r"/patent/([A-Z0-9]+)")


def _ddgs_patent_search(query: str) -> list[dict[str, str]]:
    from ddgs import DDGS

    with DDGS() as ddgs:
        results = ddgs.text(f"site:patents.google.com {query}", max_results=8)
        return [r for r in results if isinstance(r, dict)]


class PatentConnector:
    """Searches prior-art patents via PatentsView v1 or keyless Google Patents search."""

    domain = SourceDomain.PATENT
    _PATENTSVIEW_URL = "https://search.patentsview.org/api/v1/patent/"

    def __init__(
        self,
        http_client: httpx.AsyncClient,
        patentsview_api_key: str | None = None,
    ) -> None:
        self._client = http_client
        self._api_key = patentsview_api_key

    async def _search_patentsview(self, query: str) -> list[RetrievedEvidenceItem]:
        assert self._api_key is not None
        response = await self._client.post(
            self._PATENTSVIEW_URL,
            headers={"X-Api-Key": self._api_key, "Content-Type": "application/json"},
            json={
                "q": {"_text_any": {"patent_abstract": query}},
                "f": ["patent_id", "patent_title", "patent_abstract", "patent_date"],
                "o": {"size": 8},
            },
        )
        response.raise_for_status()
        payload = response.json()
        patents = payload.get("patents") if isinstance(payload, dict) else []
        if not isinstance(patents, list):
            return []

        items: list[RetrievedEvidenceItem] = []
        for idx, pat in enumerate(patents[:8], start=1):
            if not isinstance(pat, dict):
                continue
            pid = pat.get("patent_id")
            raw_title = pat.get("patent_title")
            if not isinstance(pid, str) or not isinstance(raw_title, str):
                continue
            title = sanitize_text(raw_title, max_length=280)
            summary = sanitize_text(
                pat.get("patent_abstract"),
                max_length=750,
                fallback=f"US Patent {pid}: {title}.",
            )
            pdate = pat.get("patent_date")
            canonical_url = normalize_external_url(f"https://patents.google.com/patent/US{pid}")
            try:
                items.append(
                    RetrievedEvidenceItem(
                        evidence_id=f"ev-patent-{idx}",
                        title=title,
                        source_domain=SourceDomain.PATENT,
                        canonical_url=canonical_url,
                        canonical_identifier=f"US{pid}",
                        summary=summary,
                        similarity_score=compute_lexical_similarity(query, title, summary),
                        published_or_updated_at=str(pdate)[:10] if pdate else None,
                        metadata={"provider": "PatentsView"},
                    )
                )
            except ValidationError as exc:
                logger.warning("Skipping invalid PatentsView item (%s): %s", pid, exc)
        return items

    async def _search_google_patents_fallback(self, query: str) -> list[RetrievedEvidenceItem]:
        rows = await asyncio.to_thread(_ddgs_patent_search, query)
        items: list[RetrievedEvidenceItem] = []
        for idx, row in enumerate(rows[:8], start=1):
            href = row.get("href") or row.get("link")
            raw_title = row.get("title")
            if not isinstance(href, str) or not isinstance(raw_title, str):
                continue
            normalized_url = normalize_external_url(
                href,
                default_base_url="https://patents.google.com",
            )
            title = sanitize_text(raw_title.replace(" - Google Patents", ""), max_length=280)
            summary = sanitize_text(
                row.get("body") or row.get("snippet"),
                max_length=750,
                fallback=f"Google Patents prior art: {title}.",
            )
            match = _PATENT_NUM_RE.search(normalized_url)
            ident = match.group(1) if match else f"PAT-{idx}"
            try:
                items.append(
                    RetrievedEvidenceItem(
                        evidence_id=f"ev-patent-{idx}",
                        title=title,
                        source_domain=SourceDomain.PATENT,
                        canonical_url=normalized_url,
                        canonical_identifier=ident,
                        summary=summary,
                        similarity_score=compute_lexical_similarity(query, title, summary),
                        metadata={"provider": "Google Patents"},
                    )
                )
            except ValidationError as exc:
                logger.warning("Skipping invalid Google Patents item (%s): %s", href, exc)
        return items

    async def search(
        self,
        problem_statement: str,
        focus_area: str | None = None,
    ) -> tuple[str, list[RetrievedEvidenceItem]]:
        query = extract_search_query(problem_statement, focus_area)
        if self._api_key:
            try:
                pv_items = await self._search_patentsview(query)
                if pv_items:
                    return query, pv_items
            except Exception as exc:
                logger.warning(
                    "PatentsView search failed; falling back to Google Patents: %s",
                    exc,
                )
        return query, await self._search_google_patents_fallback(query)

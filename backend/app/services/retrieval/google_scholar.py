"""Google Scholar Agent connector (CAPTCHA-free via OpenAlex + optional Serper/Tavily)."""

import logging

import httpx
from pydantic import ValidationError

from app.schemas.common import SourceDomain
from app.schemas.retrieval import RetrievedEvidenceItem
from app.services.retrieval.base import (
    compute_lexical_similarity,
    extract_search_query,
    sanitize_text,
)

logger = logging.getLogger(__name__)


def _normalize_scholar_url(raw_url: str) -> str:
    """Normalize bare DOIs (e.g., 10.xxxx/...) into canonical https://doi.org/ URLs."""
    cleaned = raw_url.strip()
    if cleaned.lower().startswith("doi:"):
        cleaned = cleaned[4:].strip()
    if cleaned.startswith("10."):
        return f"https://doi.org/{cleaned}"
    return cleaned


def _reconstruct_abstract(inverted_index: object) -> str | None:
    """Reconstruct OpenAlex abstract_inverted_index into readable plain text."""
    if not isinstance(inverted_index, dict) or not inverted_index:
        return None
    positioned: list[tuple[int, str]] = []
    for word, positions in inverted_index.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        for pos in positions:
            if isinstance(pos, int):
                positioned.append((pos, word))
    if not positioned:
        return None
    positioned.sort(key=lambda pair: pair[0])
    return " ".join(word for _, word in positioned)


class GoogleScholarConnector:
    """Searches student papers, theses, and scholarly publications without scraping CAPTCHAs."""

    domain = SourceDomain.GOOGLE_SCHOLAR
    _OPENALEX_URL = "https://api.openalex.org/works"
    _SERPER_SCHOLAR_URL = "https://google.serper.dev/scholar"
    _TAVILY_URL = "https://api.tavily.com/search"

    def __init__(
        self,
        http_client: httpx.AsyncClient,
        *,
        openalex_email: str | None = None,
        serper_api_key: str | None = None,
        tavily_api_key: str | None = None,
    ) -> None:
        self._client = http_client
        self._openalex_email = openalex_email
        self._serper_key = serper_api_key
        self._tavily_key = tavily_api_key

    async def _search_serper_scholar(self, query: str) -> list[RetrievedEvidenceItem]:
        if not self._serper_key:
            return []
        response = await self._client.post(
            self._SERPER_SCHOLAR_URL,
            headers={"X-API-KEY": self._serper_key, "Content-Type": "application/json"},
            json={"q": query, "num": 8},
        )
        response.raise_for_status()
        payload = response.json()
        organic = payload.get("organic") if isinstance(payload, dict) else []
        if not isinstance(organic, list):
            return []

        items: list[RetrievedEvidenceItem] = []
        for idx, row in enumerate(organic[:8], start=1):
            if not isinstance(row, dict):
                continue
            raw_title = row.get("title")
            link = row.get("link")
            if not isinstance(raw_title, str) or not isinstance(link, str):
                continue
            title = sanitize_text(raw_title, max_length=280)
            summary = sanitize_text(
                row.get("snippet"),
                max_length=750,
                fallback=f"Scholarly publication: {title}.",
            )
            year = row.get("year")
            cited_by = row.get("citedBy")
            metadata: dict[str, str | int | float | bool] = {"provider": "Serper Scholar"}
            if isinstance(cited_by, int):
                metadata["citations"] = cited_by
            normalized_url = _normalize_scholar_url(link)
            try:
                items.append(
                    RetrievedEvidenceItem(
                        evidence_id=f"ev-gscholar-{idx}",
                        title=title,
                        source_domain=SourceDomain.GOOGLE_SCHOLAR,
                        canonical_url=normalized_url,
                        canonical_identifier=sanitize_text(
                            str(row.get("publicationInfo") or f"GS-{idx}"),
                            max_length=180,
                        ),
                        summary=summary,
                        similarity_score=compute_lexical_similarity(query, title, summary),
                        published_or_updated_at=str(year) if year else None,
                        metadata=metadata,
                    )
                )
            except ValidationError as exc:
                logger.warning("Skipping invalid Serper scholar item (%s): %s", link, exc)
        return items

    async def _search_openalex(self, query: str) -> list[RetrievedEvidenceItem]:
        params: dict[str, str | int] = {
            "search": query,
            "per-page": 8,
            "filter": "type:dissertation|article|preprint",
        }
        if self._openalex_email:
            params["mailto"] = self._openalex_email

        response = await self._client.get(self._OPENALEX_URL, params=params)
        response.raise_for_status()
        payload = response.json()
        works = payload.get("results") if isinstance(payload, dict) else []
        if not isinstance(works, list):
            return []

        items: list[RetrievedEvidenceItem] = []
        for idx, work in enumerate(works[:8], start=1):
            if not isinstance(work, dict):
                continue
            raw_title = work.get("title") or work.get("display_name")
            primary_loc = work.get("primary_location") or {}
            landing_url = (
                primary_loc.get("landing_page_url")
                if isinstance(primary_loc, dict)
                else None
            )
            url = landing_url or work.get("doi") or work.get("id")
            if not isinstance(raw_title, str) or not isinstance(url, str):
                continue
            title = sanitize_text(raw_title, max_length=280)
            abstract = _reconstruct_abstract(work.get("abstract_inverted_index"))
            work_type = str(work.get("type") or "article")
            summary = sanitize_text(
                abstract,
                max_length=750,
                fallback=f"OpenAlex scholarly {work_type}: {title}.",
            )
            oa_id = str(work.get("id") or f"W-{idx}").split("/")[-1]
            year = work.get("publication_year")
            cited_count = int(work.get("cited_by_count") or 0)
            normalized_url = _normalize_scholar_url(url)
            try:
                items.append(
                    RetrievedEvidenceItem(
                        evidence_id=f"ev-scholar-{idx}",
                        title=title,
                        source_domain=SourceDomain.GOOGLE_SCHOLAR,
                        canonical_url=normalized_url,
                        canonical_identifier=f"OpenAlex:{oa_id}",
                        summary=summary,
                        similarity_score=compute_lexical_similarity(query, title, summary),
                        published_or_updated_at=str(year) if year else None,
                        metadata={
                            "provider": "OpenAlex",
                            "workType": work_type,
                            "citations": cited_count,
                        },
                    )
                )
            except ValidationError as exc:
                logger.warning("Skipping invalid OpenAlex scholar item (%s): %s", url, exc)
        return items

    async def _search_tavily_scholarly(self, query: str) -> list[RetrievedEvidenceItem]:
        if not self._tavily_key:
            return []
        response = await self._client.post(
            self._TAVILY_URL,
            json={
                "api_key": self._tavily_key,
                "query": f"{query} thesis OR dissertation OR student paper",
                "search_depth": "basic",
                "max_results": 5,
            },
        )
        response.raise_for_status()
        payload = response.json()
        raw_results = payload.get("results") if isinstance(payload, dict) else []
        if not isinstance(raw_results, list):
            return []
        items: list[RetrievedEvidenceItem] = []
        for idx, row in enumerate(raw_results[:5], start=1):
            if not isinstance(row, dict):
                continue
            raw_title = row.get("title")
            url = row.get("url")
            if not isinstance(raw_title, str) or not isinstance(url, str):
                continue
            normalized_url = _normalize_scholar_url(url)
            title = sanitize_text(raw_title, max_length=280)
            summary = sanitize_text(row.get("content"), max_length=750)
            try:
                items.append(
                    RetrievedEvidenceItem(
                        evidence_id=f"ev-tschol-{idx}",
                        title=title,
                        source_domain=SourceDomain.GOOGLE_SCHOLAR,
                        canonical_url=normalized_url,
                        canonical_identifier=f"ScholarWeb-{idx}",
                        summary=summary,
                        similarity_score=compute_lexical_similarity(query, title, summary),
                        metadata={"provider": "Tavily Scholar"},
                    )
                )
            except ValidationError as exc:
                logger.warning("Skipping invalid Tavily scholar item (%s): %s", url, exc)
        return items

    async def search(
        self,
        problem_statement: str,
        focus_area: str | None = None,
    ) -> tuple[str, list[RetrievedEvidenceItem]]:
        query = extract_search_query(problem_statement, focus_area)
        if self._serper_key:
            try:
                serper_items = await self._search_serper_scholar(query)
                if serper_items:
                    return query, serper_items
            except Exception as exc:
                logger.warning("Serper Scholar search failed; falling back to OpenAlex: %s", exc)

        openalex_items = await self._search_openalex(query)
        if openalex_items:
            return query, openalex_items

        if self._tavily_key:
            return query, await self._search_tavily_scholarly(query)
        return query, []

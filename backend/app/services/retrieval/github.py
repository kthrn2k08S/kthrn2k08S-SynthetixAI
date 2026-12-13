"""GitHub REST Search connector (Code Agent)."""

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


class GitHubConnector:
    """Searches public GitHub repositories via the REST Search API."""

    domain = SourceDomain.GITHUB
    _ENDPOINT = "https://api.github.com/search/repositories"

    def __init__(self, http_client: httpx.AsyncClient, token: str | None = None) -> None:
        self._client = http_client
        self._token = token

    async def _query_github(
        self,
        query: str,
        headers: dict[str, str],
        *,
        sort_by_stars: bool,
    ) -> list[object]:
        params: dict[str, str | int] = {"q": query, "per_page": 8}
        if sort_by_stars:
            params["sort"] = "stars"
            params["order"] = "desc"
        response = await self._client.get(self._ENDPOINT, params=params, headers=headers)
        response.raise_for_status()
        payload = response.json()
        raw_items = payload.get("items") if isinstance(payload, dict) else []
        return raw_items if isinstance(raw_items, list) else []

    async def search(
        self,
        problem_statement: str,
        focus_area: str | None = None,
    ) -> tuple[str, list[RetrievedEvidenceItem]]:
        # GitHub ANDs every term in `q`; concise 3-keyword queries prevent 0-hit long prompts.
        query = extract_search_query(problem_statement, focus_area, max_terms=3)
        score_query = extract_search_query(problem_statement, focus_area)
        headers = {"Accept": "application/vnd.github+json"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"

        raw_items = await self._query_github(query, headers, sort_by_stars=True)
        if not raw_items:
            broad_query = extract_search_query(problem_statement, None, max_terms=2)
            if broad_query and broad_query != query:
                query = broad_query
                raw_items = await self._query_github(query, headers, sort_by_stars=False)

        results: list[RetrievedEvidenceItem] = []
        for idx, repo in enumerate(raw_items[:8], start=1):
            if not isinstance(repo, dict):
                continue
            html_url = repo.get("html_url")
            full_name = repo.get("full_name") or repo.get("name")
            if not isinstance(html_url, str) or not isinstance(full_name, str):
                continue
            title = sanitize_text(full_name, max_length=250)
            summary = sanitize_text(
                repo.get("description"),
                max_length=750,
                fallback=f"GitHub repository {title}.",
            )
            stars = int(repo.get("stargazers_count") or 0)
            language = repo.get("language")
            metadata: dict[str, str | int | float | bool] = {"stars": stars}
            if isinstance(language, str) and language:
                metadata["language"] = language
            updated_at = repo.get("updated_at")
            try:
                results.append(
                    RetrievedEvidenceItem(
                        evidence_id=f"ev-github-{idx}",
                        title=title,
                        source_domain=SourceDomain.GITHUB,
                        canonical_url=normalize_external_url(html_url),
                        canonical_identifier=sanitize_text(full_name, max_length=180),
                        summary=summary,
                        similarity_score=compute_lexical_similarity(score_query, title, summary),
                        published_or_updated_at=str(updated_at)[:10] if updated_at else None,
                        metadata=metadata,
                    )
                )
            except ValidationError as exc:
                logger.warning("Skipping invalid GitHub item (%s): %s", full_name, exc)
        return query, results

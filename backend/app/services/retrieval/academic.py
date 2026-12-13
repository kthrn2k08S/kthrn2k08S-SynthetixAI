"""Academic Agent connector combining arXiv Atom XML and Semantic Scholar Graph API."""

import asyncio
import xml.etree.ElementTree as ET

import httpx

from app.schemas.common import SourceDomain
from app.schemas.retrieval import RetrievedEvidenceItem
from app.services.retrieval.base import (
    compute_lexical_similarity,
    extract_search_query,
    sanitize_text,
)

_ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


class AcademicConnector:
    """Concurrently queries arXiv and Semantic Scholar for academic papers."""

    domain = SourceDomain.ACADEMIC
    _ARXIV_URL = "https://export.arxiv.org/api/query"
    _S2_URL = "https://api.semanticscholar.org/graph/v1/paper/search"

    def __init__(
        self,
        http_client: httpx.AsyncClient,
        semantic_scholar_api_key: str | None = None,
    ) -> None:
        self._client = http_client
        self._s2_key = semantic_scholar_api_key

    async def _search_arxiv(self, query: str) -> list[RetrievedEvidenceItem]:
        response = await self._client.get(
            self._ARXIV_URL,
            params={
                "search_query": f"all:{query}",
                "start": 0,
                "max_results": 5,
            },
        )
        response.raise_for_status()
        root = ET.fromstring(response.text)
        items: list[RetrievedEvidenceItem] = []
        for idx, entry in enumerate(root.findall("atom:entry", _ATOM_NS), start=1):
            raw_id = entry.findtext("atom:id", default="", namespaces=_ATOM_NS).strip()
            raw_title = entry.findtext("atom:title", default="", namespaces=_ATOM_NS)
            raw_summary = entry.findtext("atom:summary", default="", namespaces=_ATOM_NS)
            published = entry.findtext("atom:published", default="", namespaces=_ATOM_NS)
            if not raw_id or not raw_title:
                continue
            arxiv_id = raw_id.rstrip("/").split("/")[-1]
            title = sanitize_text(raw_title, max_length=280)
            summary = sanitize_text(raw_summary, max_length=750)
            items.append(
                RetrievedEvidenceItem(
                    evidence_id=f"ev-arxiv-{idx}",
                    title=title,
                    source_domain=SourceDomain.ACADEMIC,
                    canonical_url=raw_id,
                    canonical_identifier=f"arXiv:{arxiv_id}",
                    summary=summary,
                    similarity_score=compute_lexical_similarity(query, title, summary),
                    published_or_updated_at=published[:10] if published else None,
                    metadata={"provider": "arXiv"},
                )
            )
        return items

    async def _search_semantic_scholar(self, query: str) -> list[RetrievedEvidenceItem]:
        headers: dict[str, str] = {}
        if self._s2_key:
            headers["x-api-key"] = self._s2_key
        response = await self._client.get(
            self._S2_URL,
            params={
                "query": query,
                "limit": 5,
                "fields": "title,abstract,url,year,citationCount,externalIds",
            },
            headers=headers,
        )
        response.raise_for_status()
        payload = response.json()
        raw_papers = payload.get("data") if isinstance(payload, dict) else []
        if not isinstance(raw_papers, list):
            return []

        items: list[RetrievedEvidenceItem] = []
        for idx, paper in enumerate(raw_papers, start=1):
            if not isinstance(paper, dict):
                continue
            raw_title = paper.get("title")
            paper_id = paper.get("paperId")
            url = paper.get("url") or (
                f"https://www.semanticscholar.org/paper/{paper_id}" if paper_id else None
            )
            if not isinstance(raw_title, str) or not isinstance(url, str):
                continue
            title = sanitize_text(raw_title, max_length=280)
            summary = sanitize_text(
                paper.get("abstract"),
                max_length=750,
                fallback=f"Semantic Scholar indexed paper: {title}.",
            )
            ext = paper.get("externalIds") if isinstance(paper.get("externalIds"), dict) else {}
            ident = ext.get("DOI") or ext.get("ArXiv") or paper_id or title[:40]
            year = paper.get("year")
            citations = int(paper.get("citationCount") or 0)
            items.append(
                RetrievedEvidenceItem(
                    evidence_id=f"ev-s2-{idx}",
                    title=title,
                    source_domain=SourceDomain.ACADEMIC,
                    canonical_url=url,
                    canonical_identifier=sanitize_text(str(ident), max_length=180),
                    summary=summary,
                    similarity_score=compute_lexical_similarity(query, title, summary),
                    published_or_updated_at=str(year) if year else None,
                    metadata={"provider": "Semantic Scholar", "citations": citations},
                )
            )
        return items

    async def search(
        self,
        problem_statement: str,
        focus_area: str | None = None,
    ) -> tuple[str, list[RetrievedEvidenceItem]]:
        query = extract_search_query(problem_statement, focus_area)
        arxiv_res, s2_res = await asyncio.gather(
            self._search_arxiv(query),
            self._search_semantic_scholar(query),
            return_exceptions=True,
        )

        merged: list[RetrievedEvidenceItem] = []
        seen_titles: set[str] = set()
        errors: list[BaseException] = []

        for sub_result in (arxiv_res, s2_res):
            if isinstance(sub_result, BaseException):
                errors.append(sub_result)
                continue
            for item in sub_result:
                key = item.title.lower().strip()
                if key in seen_titles:
                    continue
                seen_titles.add(key)
                merged.append(item)

        if len(errors) == 2:
            raise RuntimeError(f"Academic sources failed: {errors[0]}")

        merged.sort(key=lambda item: item.similarity_score, reverse=True)
        return query, merged[:8]

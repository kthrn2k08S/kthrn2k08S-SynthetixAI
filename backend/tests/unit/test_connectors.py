"""Unit tests with respx for all 5 retrieval connectors."""

import httpx
import respx

from app.schemas.common import SourceDomain
from app.services.retrieval.academic import AcademicConnector
from app.services.retrieval.github import GitHubConnector
from app.services.retrieval.google_scholar import GoogleScholarConnector
from app.services.retrieval.market_news import MarketNewsConnector
from app.services.retrieval.patent import PatentConnector


@respx.mock
async def test_github_connector_sanitizes_and_scores() -> None:
    respx.get("https://api.github.com/search/repositories").mock(
        return_value=httpx.Response(
            200,
            json={
                "items": [
                    {
                        "full_name": "acme/code-guard",
                        "html_url": "https://github.com/acme/code-guard",
                        "description": "<b>Security</b> PR scanner for code reviews",
                        "stargazers_count": 420,
                        "language": "Python",
                        "updated_at": "2026-10-01T12:00:00Z",
                    }
                ]
            },
        )
    )
    async with httpx.AsyncClient() as client:
        connector = GitHubConnector(client)
        query, items = await connector.search("Automated security pull request scanner")

    assert "security" in query
    assert len(items) == 1
    assert items[0].source_domain == SourceDomain.GITHUB
    assert "<b>" not in items[0].summary
    assert items[0].metadata["stars"] == 420


@respx.mock
async def test_academic_connector_merges_arxiv_and_semantic_scholar() -> None:
    arxiv_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>http://arxiv.org/abs/2501.00001v1</id>
        <title>Automated Pull Request Review via Static Analysis</title>
        <summary>We study security defect detection in pull requests.</summary>
        <published>2025-01-05T00:00:00Z</published>
      </entry>
    </feed>"""
    respx.get("https://export.arxiv.org/api/query").mock(
        return_value=httpx.Response(200, text=arxiv_xml)
    )
    respx.get("https://api.semanticscholar.org/graph/v1/paper/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [
                    {
                        "paperId": "s2-123",
                        "title": "LLM Agents for Vulnerability Triage",
                        "abstract": "Empirical study of multi-agent triage.",
                        "url": "https://www.semanticscholar.org/paper/s2-123",
                        "year": 2025,
                        "citationCount": 14,
                        "externalIds": {"DOI": "10.1000/test"},
                    }
                ]
            },
        )
    )
    async with httpx.AsyncClient() as client:
        connector = AcademicConnector(client)
        _, items = await connector.search("Automated pull request security vulnerability triage")

    assert len(items) == 2
    assert all(i.source_domain == SourceDomain.ACADEMIC for i in items)


@respx.mock
async def test_google_scholar_connector_uses_openalex_without_captcha() -> None:
    respx.get("https://api.openalex.org/works").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {
                        "id": "https://openalex.org/W99999",
                        "title": "Student Thesis on Multi-Agent Code Verification",
                        "type": "dissertation",
                        "publication_year": 2025,
                        "cited_by_count": 3,
                        "primary_location": {
                            "landing_page_url": "https://university.edu/theses/99999"
                        },
                        "abstract_inverted_index": {
                            "This": [0],
                            "thesis": [1],
                            "evaluates": [2],
                            "code": [3],
                            "security": [4],
                        },
                    }
                ]
            },
        )
    )
    async with httpx.AsyncClient() as client:
        connector = GoogleScholarConnector(client)
        _, items = await connector.search("Multi-agent code security verification")

    assert len(items) == 1
    assert items[0].source_domain == SourceDomain.GOOGLE_SCHOLAR
    assert items[0].canonical_identifier == "OpenAlex:W99999"
    assert items[0].summary == "This thesis evaluates code security"
    assert items[0].metadata["workType"] == "dissertation"


@respx.mock
async def test_patent_connector_patentsview_and_fallback(monkeypatch) -> None:
    respx.post("https://search.patentsview.org/api/v1/patent/").mock(
        return_value=httpx.Response(
            200,
            json={
                "patents": [
                    {
                        "patent_id": "11999888",
                        "patent_title": "Automated Patch Verification Pipeline",
                        "patent_abstract": "Method for validating code security patches.",
                        "patent_date": "2024-06-15",
                    }
                ]
            },
        )
    )
    async with httpx.AsyncClient() as client:
        connector = PatentConnector(client, patentsview_api_key="pv-key")
        _, items = await connector.search("Automated security patch verification")

    assert len(items) == 1
    assert items[0].source_domain == SourceDomain.PATENT
    assert items[0].canonical_identifier == "US11999888"

    # Keyless fallback via DuckDuckGo
    monkeypatch.setattr(
        "app.services.retrieval.patent._ddgs_patent_search",
        lambda _q: [
            {
                "title": "US12345678B2 - Code Diff Analyzer - Google Patents",
                "href": "https://patents.google.com/patent/US12345678B2/en",
                "body": "System for scanning software pull requests.",
            }
        ],
    )
    async with httpx.AsyncClient() as client:
        fallback = PatentConnector(client, patentsview_api_key=None)
        _, fb_items = await fallback.search("Code diff analyzer")

    assert len(fb_items) == 1
    assert fb_items[0].canonical_identifier == "US12345678B2"


@respx.mock
async def test_market_news_connector_hn_and_ddg(monkeypatch) -> None:
    respx.get("https://hn.algolia.com/api/v1/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "hits": [
                    {
                        "objectID": "40001",
                        "title": "Show HN: OpenGuard PR Security Bot",
                        "url": "https://openguard.dev",
                        "points": 120,
                        "created_at": "2026-01-10T00:00:00Z",
                    }
                ]
            },
        )
    )
    monkeypatch.setattr("app.services.retrieval.market_news._ddgs_market_search", lambda _q: [])
    async with httpx.AsyncClient() as client:
        connector = MarketNewsConnector(client)
        _, items = await connector.search("OpenGuard PR security bot")

    assert len(items) == 1
    assert items[0].source_domain == SourceDomain.MARKET_NEWS
    assert items[0].canonical_identifier == "HN:40001"


async def test_patent_and_market_connectors_normalize_urls_and_skip_invalid(
    monkeypatch, caplog
) -> None:
    monkeypatch.setattr(
        "app.services.retrieval.patent._ddgs_patent_search",
        lambda _q: [
            {
                "title": "US7778889B2 - Relative Patent Path - Google Patents",
                "href": "/patent/US7778889B2/en",
                "body": "Relative Google Patents path should normalize cleanly.",
            },
            {
                "title": "US9990001B1 - Bare Host Patent - Google Patents",
                "href": "patents.google.com/patent/US9990001B1/en",
                "body": "Bare host without scheme should normalize cleanly.",
            },
            {
                "title": "Malformed Patent Entry",
                "href": "javascript:alert(1)",
                "body": "Unsafe URL must be skipped rather than failing the connector.",
            },
        ],
    )
    async with httpx.AsyncClient() as client:
        patent_conn = PatentConnector(client, patentsview_api_key=None)
        _, patent_items = await patent_conn.search("Relative patent path analyzer")

    assert [str(item.canonical_url) for item in patent_items] == [
        "https://patents.google.com/patent/US7778889B2/en",
        "https://patents.google.com/patent/US9990001B1/en",
    ]
    assert "Skipping invalid Google Patents item" in caplog.text

    monkeypatch.setattr(
        "app.services.retrieval.market_news._ddgs_market_search",
        lambda _q: [
            {
                "title": "Bare Host Startup Launch",
                "href": "news.example.com/launches/ai-auditor",
                "body": "Bare host market result.",
            },
            {
                "title": "Corrupt Market URL",
                "href": "ftp://invalid.example.org/file",
                "body": "Unsupported scheme should be skipped.",
            },
        ],
    )
    with respx.mock:
        respx.get("https://hn.algolia.com/api/v1/search").mock(
            return_value=httpx.Response(200, json={"hits": []})
        )
        async with httpx.AsyncClient() as client:
            market_conn = MarketNewsConnector(client)
            _, market_items = await market_conn.search("Startup launch ai auditor")

    assert len(market_items) == 1
    assert str(market_items[0].canonical_url) == "https://news.example.com/launches/ai-auditor"
    assert "Skipping invalid DuckDuckGo market item" in caplog.text


async def test_long_prompt_broadens_github_and_market_queries(monkeypatch) -> None:
    """Long prompts send concise 3-term queries and broaden to 2-term fallback on 0 hits."""
    long_prompt = (
        "Autonomous multi-sensor cold-chain vaccine spoilage monitor with LoRaWAN "
        "telemetry and customs compliance alerts for rural pharmacies."
    )
    github_queries: list[str] = []
    hn_queries: list[str] = []

    def _gh_handler(request: httpx.Request) -> httpx.Response:
        q = request.url.params["q"]
        github_queries.append(q)
        if len(github_queries) == 1:
            return httpx.Response(200, json={"items": []})
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "full_name": "acme/coldchain-monitor",
                        "html_url": "https://github.com/acme/coldchain-monitor",
                        "description": "Cold chain vaccine sensor monitoring.",
                        "stargazers_count": 42,
                    }
                ]
            },
        )

    def _hn_handler(request: httpx.Request) -> httpx.Response:
        q = request.url.params["query"]
        hn_queries.append(q)
        if len(hn_queries) == 1:
            return httpx.Response(200, json={"hits": []})
        return httpx.Response(
            200,
            json={
                "hits": [
                    {
                        "objectID": "99123",
                        "title": "Cold-chain vaccine sensor telemetry startup",
                        "url": "https://example.com/coldchain",
                        "points": 55,
                    }
                ]
            },
        )

    monkeypatch.setattr("app.services.retrieval.market_news._ddgs_market_search", lambda _q: [])

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda req: (
                _gh_handler(req)
                if "api.github.com" in req.url.host
                else _hn_handler(req)
            )
        )
    ) as client:
        gh_query, gh_items = await GitHubConnector(client).search(long_prompt, "HealthTech")
        mk_query, mk_items = await MarketNewsConnector(client).search(long_prompt, "HealthTech")

    assert len(github_queries[0].split()) <= 3
    assert len(github_queries[1].split()) <= 2
    assert len(gh_items) == 1
    assert gh_query == github_queries[1]

    assert len(hn_queries[0].split()) <= 3
    assert len(hn_queries[1].split()) <= 2
    assert len(mk_items) == 1
    assert len(mk_query.split()) <= 3

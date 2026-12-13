"""Shared retrieval connector protocol, query extraction, sanitization, and scoring."""

import html
import re
from typing import Protocol

from app.schemas.common import SourceDomain
from app.schemas.retrieval import RetrievedEvidenceItem

_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "build", "by", "can", "create",
        "for", "from", "hackathon", "have", "how", "i", "idea", "in", "into", "is",
        "it", "make", "of", "on", "or", "our", "platform", "problem", "project",
        "solution", "system", "that", "the", "their", "this", "to", "tool", "using",
        "we", "with", "would", "app", "application", "users", "user",
    }
)

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")
_WORD_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{1,}")
_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
_BARE_HOST_RE = re.compile(r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/|$)")


def normalize_external_url(raw_url: str, *, default_base_url: str | None = None) -> str:
    """Normalize bare or relative URLs to https:// while preserving explicit schemes."""
    cleaned = raw_url.strip()
    if not cleaned or _SCHEME_RE.match(cleaned):
        return cleaned
    if cleaned.startswith("//"):
        return f"https:{cleaned}"
    if cleaned.startswith("/") and default_base_url:
        return f"{default_base_url.rstrip('/')}{cleaned}"
    if default_base_url and not cleaned.startswith("/") and "." not in cleaned.split("/", 1)[0]:
        return f"{default_base_url.rstrip('/')}/{cleaned}"
    if _BARE_HOST_RE.match(cleaned):
        return f"https://{cleaned}"
    return cleaned


def sanitize_text(
    value: str | None,
    *,
    max_length: int = 800,
    fallback: str = "No summary available.",
) -> str:
    """Strip HTML tags, unescape entities, collapse whitespace, and bound length."""
    if not value:
        return fallback
    unescaped = html.unescape(str(value))
    stripped = _HTML_TAG_RE.sub(" ", unescaped)
    normalized = _WHITESPACE_RE.sub(" ", stripped).strip()
    if not normalized:
        return fallback
    if len(normalized) <= max_length:
        return normalized
    return normalized[: max_length - 3].rstrip() + "..."


def extract_search_query(
    problem_statement: str,
    focus_area: str | None = None,
    *,
    max_terms: int = 7,
) -> str:
    """Extract concise, high-signal search keywords from a problem statement."""
    combined = f"{focus_area} {problem_statement}" if focus_area else problem_statement
    tokens = [tok.lower() for tok in _WORD_RE.findall(combined)]
    seen: set[str] = set()
    keywords: list[str] = []
    for tok in tokens:
        if tok in _STOPWORDS or tok.isdigit() or tok in seen:
            continue
        seen.add(tok)
        keywords.append(tok)
        if len(keywords) >= max_terms:
            break
    if not keywords:
        return sanitize_text(problem_statement, max_length=120, fallback="software innovation")
    return " ".join(keywords)


def compute_lexical_similarity(query: str, title: str, summary: str) -> int:
    """Compute bounded deterministic lexical overlap score (0..100)."""
    query_terms = {t.lower() for t in _WORD_RE.findall(query) if t.lower() not in _STOPWORDS}
    if not query_terms:
        return 35
    doc_terms = {t.lower() for t in _WORD_RE.findall(f"{title} {title} {summary}")}
    if not doc_terms:
        return 10
    overlap = len(query_terms & doc_terms)
    ratio = overlap / len(query_terms)
    title_terms = {t.lower() for t in _WORD_RE.findall(title)}
    title_bonus = 15 if (query_terms & title_terms) else 0
    score = int(round(15 + ratio * 70 + title_bonus))
    return max(5, min(98, score))


class RetrievalConnector(Protocol):
    """Contract for each specialized async prior-art retrieval agent."""

    domain: SourceDomain

    async def search(
        self,
        problem_statement: str,
        focus_area: str | None = None,
    ) -> tuple[str, list[RetrievedEvidenceItem]]:
        """Execute search and return `(query_used, items)`."""

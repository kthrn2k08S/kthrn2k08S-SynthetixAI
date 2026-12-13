"""Shared prompt-formatting and evidence-ID sanitization helpers for debate agents."""

from app.schemas.retrieval import RetrievalSwarmResult, RetrievedEvidenceItem


def format_evidence_for_prompt(retrieval: RetrievalSwarmResult) -> str:
    """Render retrieved prior-art items into a concise structured prompt context."""
    lines: list[str] = []
    if retrieval.failed_domains:
        failed = ", ".join(d.value for d in retrieval.failed_domains)
        lines.append(f"NOTE: Upstream retrieval unavailable/timed out for: {failed}.")

    if not retrieval.aggregated_items:
        lines.append("NO PRIOR-ART MATCHES FOUND across active retrieval domains.")
        return "\n".join(lines)

    lines.append("RETRIEVED PRIOR-ART EVIDENCE (sorted by initial lexical similarity):")
    for item in retrieval.aggregated_items[:25]:
        lines.append(
            f"- [{item.evidence_id}] ({item.source_domain.value}) {item.title} | "
            f"ID={item.canonical_identifier} | initialScore={item.similarity_score}% | "
            f"Summary: {item.summary[:260]}"
        )
    return "\n".join(lines)


def filter_known_evidence_ids(
    cited_ids: list[str],
    items: list[RetrievedEvidenceItem],
) -> list[str]:
    """Keep only evidence IDs that actually exist in the retrieved evidence set."""
    known = {item.evidence_id for item in items}
    deduped: list[str] = []
    for eid in cited_ids:
        if eid in known and eid not in deduped:
            deduped.append(eid)
    return deduped

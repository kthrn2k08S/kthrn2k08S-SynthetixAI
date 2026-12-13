# Data Model & Strict Schema Contracts: SynthetixAI

**Feature**: `001-idea-validator` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

All backend models use **Pydantic v2** with `ConfigDict(strict=True, alias_generator=to_camel, populate_by_name=True, extra="forbid")` so Python internals stay snake_case while wire JSON consistently exposes `camelCase` fields and `UPPER_SNAKE` enum values.

## 1. Enumerations

| Enum | Values | Description |
|---|---|---|
| `SourceDomain` | `GITHUB`, `ACADEMIC`, `GOOGLE_SCHOLAR`, `PATENT`, `MARKET_NEWS` | 5 parallel retrieval agent source domains |
| `AgentExecutionStatus` | `PENDING`, `RUNNING`, `SUCCEEDED`, `EMPTY`, `FAILED`, `TIMED_OUT` | Per-agent execution outcome |
| `DebateRole` | `PROPONENT`, `OPPONENT`, `JUDGE` | Sequential debate stage role |
| `VerdictClassification` | `ALREADY_SOLVED`, `UNSOLVED` | Explicit binary Judge determination |
| `ValidationRunStatus` | `QUEUED`, `RETRIEVING`, `DEBATING_PROPONENT`, `DEBATING_OPPONENT`, `DEBATING_JUDGE`, `COMPLETED`, `FAILED` | Overall run lifecycle state |

## 2. Core Entities & Validation Rules

### `ValidationCreateInput` (Ingress Request)
- `problem_statement` (`problemStatement`): `str`, trimmed, `min_length=20`, `max_length=5000`, rejects whitespace-only strings.
- `focus_area` (`focusArea`, optional): `str | None`, `max_length=120`.

### `RetrievedEvidenceItem`
- `evidence_id` (`evidenceId`): `str` (deterministic short ID e.g. `ev-scholar-1`, non-empty).
- `title`: `str`, `min_length=1`, `max_length=300` (sanitized plain text, HTML stripped).
- `source_domain` (`sourceDomain`): `SourceDomain` (`GITHUB`, `ACADEMIC`, `GOOGLE_SCHOLAR`, `PATENT`, `MARKET_NEWS`).
- `canonical_url` (`canonicalUrl`): `HttpUrl`.
- `canonical_identifier` (`canonicalIdentifier`): `str` (e.g., `owner/repo`, `arXiv:2401.12345`, `OpenAlex:W123456`, `US11223344B2`, or domain slug).
- `summary`: `str`, `min_length=1`, `max_length=800`.
- `similarity_score` (`similarityScore`): `int`, `ge=0`, `le=100`.
- `published_or_updated_at` (`publishedOrUpdatedAt`, optional): `str | None`.
- `metadata` (optional): `dict[str, str | int | float | bool]` (e.g., stars, citations, thesis/publication type, patent assignee).

### `AgentRetrievalSummary`
- `source_domain` (`sourceDomain`): `SourceDomain`.
- `status`: `AgentExecutionStatus`.
- `query_used` (`queryUsed`): `str`.
- `items`: `list[RetrievedEvidenceItem]` (up to 8 per agent).
- `duration_ms` (`durationMs`): `int`, `ge=0`.
- `error_message` (`errorMessage`, optional): `str | None` (sanitized user-safe message if `FAILED` or `TIMED_OUT`).

### `RetrievalSwarmResult`
- `agents`: `list[AgentRetrievalSummary]` (exactly 5 entries covering all 5 `SourceDomain` values).
- `aggregated_items` (`aggregatedItems`): `list[RetrievedEvidenceItem]` (deduplicated by canonical URL/identifier, sorted by `similarity_score` descending).
- `has_partial_failures` (`hasPartialFailures`): `bool`.
- `failed_domains` (`failedDomains`): `list[SourceDomain]`.
- `total_duration_ms` (`totalDurationMs`): `int`, `ge=0`.

### `ProponentArgument` (Debate Stage 1)
- `role`: `Literal["PROPONENT"]`
- `thesis`: `str`, `min_length=20`, `max_length=1000`
- `supporting_points` (`supportingPoints`): `list[str]`, `min_length=2`, `max_length=6`
- `feasibility_highlights` (`feasibilityHighlights`): `list[str]`, `min_length=1`, `max_length=4`
- `cited_evidence_ids` (`citedEvidenceIds`): `list[str]`

### `OpponentArgument` (Debate Stage 2)
- `role`: `Literal["OPPONENT"]`
- `thesis`: `str`, `min_length=20`, `max_length=1000`
- `flaws_and_risks` (`flawsAndRisks`): `list[str]`, `min_length=2`, `max_length=6`
- `saturation_signals` (`saturationSignals`): `list[str]`, `min_length=1`, `max_length=4`
- `duplicate_projects` (`duplicateProjects`): `list[str]`
- `rebuttal_to_proponent` (`rebuttalToProponent`): `str`, `min_length=20`, `max_length=1000`
- `cited_evidence_ids` (`citedEvidenceIds`): `list[str]`

### `ActionableRecommendation`
- `rank`: `int`, `ge=1`, `le=10`
- `title`: `str`, `min_length=5`, `max_length=120`
- `action`: `str`, `min_length=20`, `max_length=600`
- `differentiation_impact` (`differentiationImpact`): `str`, `min_length=10`, `max_length=400`

### `MatchedPriorArt` (Ordered Output Item)
- `evidence_id` (`evidenceId`): `str`
- `title`: `str`
- `source_domain` (`sourceDomain`): `SourceDomain`
- `canonical_url` (`canonicalUrl`): `HttpUrl`
- `canonical_identifier` (`canonicalIdentifier`): `str`
- `summary`: `str`
- `similarity_score` (`similarityScore`): `int`, `ge=0`, `le=100`
- `overlap_reason` (`overlapReason`): `str`, `min_length=10`, `max_length=400`

### `ValidationVerdict` (Debate Stage 3 - Judge Output)
- `role`: `Literal["JUDGE"]`
- `overall_similarity_percentage` (`overallSimilarityPercentage`): `int`, `ge=0`, `le=100`
- `viability_novelty_rating` (`viabilityNoveltyRating`): `int`, `ge=1`, `le=10`
- `verdict`: `VerdictClassification` (`ALREADY_SOLVED` | `UNSOLVED`)
- `verdict_rationale` (`verdictRationale`): `str`, `min_length=30`, `max_length=1500`
- `matched_items` (`matchedItems`): `list[MatchedPriorArt]` (model validator enforces non-increasing `similarity_score` order)
- `recommendations`: `list[ActionableRecommendation]` (`min_length=10`, `max_length=10`, model validator enforces contiguous unique ranks `[1..10]`)
- `judge_synthesis` (`judgeSynthesis`): `str`, `min_length=30`, `max_length=1500`

### `ValidationReport` (Complete Run Output)
- `validation_id` (`validationId`): `str`
- `problem_statement` (`problemStatement`): `str`
- `status`: `ValidationRunStatus`
- `created_at` (`createdAt`): `datetime` (UTC ISO-8601)
- `completed_at` (`completedAt`, optional): `datetime | None`
- `retrieval`: `RetrievalSwarmResult | None`
- `proponent`: `ProponentArgument | None`
- `opponent`: `OpponentArgument | None`
- `verdict`: `ValidationVerdict | None`
- `error`: `APIErrorDetail | None`

## 3. State Transitions

```text
QUEUED
  │
  ▼
RETRIEVING  (5 agents execute concurrently: GITHUB, ACADEMIC, GOOGLE_SCHOLAR, PATENT, MARKET_NEWS)
  │         (each emits AGENT_STARTED -> AGENT_COMPLETED with SUCCEEDED | EMPTY | FAILED | TIMED_OUT)
  ▼
DEBATING_PROPONENT  (emits DEBATE_STAGE_STARTED(PROPONENT) -> DEBATE_PROPONENT_COMPLETED)
  │
  ▼
DEBATING_OPPONENT   (emits DEBATE_STAGE_STARTED(OPPONENT) -> DEBATE_OPPONENT_COMPLETED)
  │
  ▼
DEBATING_JUDGE      (emits DEBATE_STAGE_STARTED(JUDGE))
  │
  ├──► COMPLETED    (strict ValidationVerdict with 10 recommendations validated & stored; emits VALIDATION_COMPLETED)
  └──► FAILED       (unrecoverable LLM/orchestration failure; emits VALIDATION_FAILED)
```

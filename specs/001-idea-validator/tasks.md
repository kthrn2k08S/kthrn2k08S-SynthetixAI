---

description: "Actionable, dependency-ordered task list for SynthetixAI Multi-Agent Idea Validator"
---

# Tasks: SynthetixAI Multi-Agent Idea Validator

**Input**: Design documents from `/specs/001-idea-validator/`
**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/openapi.yaml](./contracts/openapi.yaml), [contracts/types.ts](./contracts/types.ts), [contracts/ui-contract.md](./contracts/ui-contract.md), [quickstart.md](./quickstart.md)

**Tests**: Included per ratified Constitution Principle V (`Contract & Execution Verification`) and [plan.md](./plan.md) (`pytest` contract/integration/unit + `vitest` UI tests).

**Organization**: Tasks are grouped by user story (`US1`–`US4`) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (`[US1]`, `[US2]`, `[US3]`, `[US4]`) for story phases only

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Initialize the decoupled `backend/` + `frontend/` repository layout, CI workflow, deployment configs, and environment templates.

- [X] T001 Create decoupled project directories (`backend/app/`, `backend/tests/`, `frontend/src/`, `.github/workflows/`) and root `.gitignore` excluding `.env`, `.env.local`, `.venv/`, `node_modules/`, and `.next/`
- [X] T002 [P] Initialize Python 3.12+ FastAPI package metadata (`fastapi`, `uvicorn[standard]`, `httpx`, `pydantic>=2.9`, `pydantic-settings`, `google-genai`, `openai`, `ddgs`, `pytest`, `pytest-asyncio`, `respx`, `ruff`) in `backend/pyproject.toml`
- [X] T003 [P] Initialize Next.js (App Router), TypeScript, Tailwind CSS, `lucide-react`, `motion`, `vitest`, and `@testing-library/react` configuration in `frontend/package.json`, `frontend/tsconfig.json`, and `frontend/next.config.ts`
- [X] T004 [P] Create environment variable placeholder templates in `backend/.env.example` and `frontend/.env.example` (zero real keys per Constitution Principle IV)
- [X] T005 [P] Create Render deployment manifest in `backend/render.yaml`, Vercel deployment config in `frontend/vercel.json`, and GitHub Actions CI workflow in `.github/workflows/ci.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core configuration, unified error contract, strict Pydantic v2 schemas, LLM provider abstraction, TTL run/SSE store, and frontend design tokens/UI primitives that block all user stories.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T006 Implement environment-only `Settings` loader (`LLM_PROVIDER`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, optional connector keys, timeouts, `CORS_ORIGINS`) in `backend/app/core/config.py`
- [X] T007 [P] Implement domain exceptions and unified `APIError` JSON exception handlers (`400`, `404`, `409`, `422`, `429`, `500`) matching `contracts/openapi.yaml` in `backend/app/core/errors.py`
- [X] T008 [P] Create shared strict `CamelModel` base, enums (`SourceDomain` including `GOOGLE_SCHOLAR`, `AgentExecutionStatus`, `DebateRole`, `VerdictClassification`, `ValidationRunStatus`), `PaginationMeta`, and `APIErrorDetail` in `backend/app/schemas/common.py`
- [X] T009 [P] Create strict retrieval Pydantic v2 models citing `data-model.md` (`RetrievedEvidenceItem.evidence_id`, `RetrievedEvidenceItem.title`, `RetrievedEvidenceItem.source_domain`, `RetrievedEvidenceItem.canonical_url`, `RetrievedEvidenceItem.canonical_identifier`, `RetrievedEvidenceItem.summary`, `RetrievedEvidenceItem.similarity_score`, `RetrievedEvidenceItem.published_or_updated_at`, `RetrievedEvidenceItem.metadata`, `AgentRetrievalSummary.source_domain`, `AgentRetrievalSummary.status`, `AgentRetrievalSummary.query_used`, `AgentRetrievalSummary.items`, `AgentRetrievalSummary.duration_ms`, `AgentRetrievalSummary.error_message`, `RetrievalSwarmResult.agents`, `RetrievalSwarmResult.aggregated_items`, `RetrievalSwarmResult.has_partial_failures`, `RetrievalSwarmResult.failed_domains`, `RetrievalSwarmResult.total_duration_ms`) in `backend/app/schemas/retrieval.py`
- [X] T010 [P] Create strict validation and debate Pydantic v2 models citing `data-model.md` (`ValidationCreateInput.problem_statement`, `ValidationCreateInput.focus_area`, `ProponentArgument.role`, `ProponentArgument.thesis`, `ProponentArgument.supporting_points`, `ProponentArgument.feasibility_highlights`, `ProponentArgument.cited_evidence_ids`, `OpponentArgument.role`, `OpponentArgument.thesis`, `OpponentArgument.flaws_and_risks`, `OpponentArgument.saturation_signals`, `OpponentArgument.duplicate_projects`, `OpponentArgument.rebuttal_to_proponent`, `OpponentArgument.cited_evidence_ids`, `ActionableRecommendation.rank`, `ActionableRecommendation.title`, `ActionableRecommendation.action`, `ActionableRecommendation.differentiation_impact`, `MatchedPriorArt.evidence_id`, `MatchedPriorArt.title`, `MatchedPriorArt.source_domain`, `MatchedPriorArt.canonical_url`, `MatchedPriorArt.canonical_identifier`, `MatchedPriorArt.summary`, `MatchedPriorArt.similarity_score`, `MatchedPriorArt.overlap_reason`, `ValidationVerdict.role`, `ValidationVerdict.overall_similarity_percentage`, `ValidationVerdict.viability_novelty_rating`, `ValidationVerdict.verdict`, `ValidationVerdict.verdict_rationale`, `ValidationVerdict.matched_items`, `ValidationVerdict.recommendations`, `ValidationVerdict.judge_synthesis`, `ValidationReport.validation_id`, `ValidationReport.problem_statement`, `ValidationReport.status`, `ValidationReport.created_at`, `ValidationReport.completed_at`, `ValidationReport.retrieval`, `ValidationReport.proponent`, `ValidationReport.opponent`, `ValidationReport.verdict`, `ValidationReport.error`) in `backend/app/schemas/validation.py`
- [X] T011 [P] Create typed SSE progress event models matching `ValidationProgressEvent` in `backend/app/schemas/events.py`
- [X] T012 Implement provider-agnostic async `LLMClient` protocol and factory in `backend/app/services/llm/base.py`, Google Gemini structured-output client (`google-genai`) in `backend/app/services/llm/gemini_client.py`, and OpenAI structured-output client (`openai`) in `backend/app/services/llm/openai_client.py`
- [X] T013 Implement `asyncio.Lock`-protected in-memory TTL `ValidationStore` with atomic `Idempotency-Key` claim/hash verification, run state lifecycle transitions per `data-model.md`, and SSE event replay buffer + subscriber queues in `backend/app/services/validation_store.py`
- [X] T014 Implement `GET /api/v1/health` route in `backend/app/api/v1/health.py` and FastAPI app factory with lifespan-managed `httpx.AsyncClient`, CORS middleware, and unified error handlers in `backend/app/main.py`
- [X] T015 [P] Configure Tailwind semantic design tokens, `emil-design-eng` easing variables (`--ease-out`, `--ease-in-out`), hover pointer media queries, and reduced-motion rules in `frontend/src/app/globals.css` and root `MotionConfig reducedMotion="user"` layout in `frontend/src/app/layout.tsx`
- [X] T016 [P] Mirror TypeScript API contracts (`ValidationProgressEvent`, 5-domain `SourceDomain`, 10-item `ActionableRecommendation`, branded IDs) in `frontend/src/lib/api/types.ts` and implement boundary-validated fetch/SSE client in `frontend/src/lib/api/client.ts`
- [X] T017 [P] Create composable UI primitives (`Card`, `Badge`, tactile `Button` with `active:scale-[0.97]`) per `contracts/ui-contract.md` in `frontend/src/components/ui/Card.tsx`, `frontend/src/components/ui/Badge.tsx`, and `frontend/src/components/ui/Button.tsx`

**Checkpoint**: Foundation ready — user story implementation can now begin in parallel across backend and frontend.

---

## Phase 3: User Story 1 - Submit Problem Statement and Receive Validation Verdict (Priority: P1) 🎯 MVP

**Goal**: Enable users to submit a problem statement (`20–5000` chars), run the 5-agent parallel Retrieval Swarm and 3-agent sequential Debate Engine, and view the Verdict summary (`0–100%` similarity, `1–10` rating, `ALREADY_SOLVED`/`UNSOLVED`) plus the top 3 immediate recommendations with the **"Show 7 More Recommendations"** toggle for ranks `4–10`.

**Independent Test**: Submit a valid idea on the dashboard (or via `POST /api/v1/validations` + `GET /api/v1/validations/{validationId}`) and verify 5-agent parallel execution, sequential `Proponent` -> `Opponent` -> `Judge` flow, strict bounded verdict fields, and 10 ranked recommendations where only ranks 1–3 appear initially until toggled.

### Tests for User Story 1

- [X] T018 [P] [US1] Write contract tests verifying strict Pydantic bounds (`ValidationCreateInput`, 5-agent `RetrievalSwarmResult`, `ValidationVerdict` 0–100% / 1–10 / 10 contiguous ranks `1..10`, camelCase serialization, rejection of malformed inputs) in `backend/tests/contract/test_schemas.py`
- [X] T019 [P] [US1] Write API contract tests verifying `POST /api/v1/validations` (`202`, `422` boundary validation, `Idempotency-Key` `409`/`422`/replay) and unified `APIErrorResponse` format in `backend/tests/contract/test_api_contract.py`
- [X] T020 [P] [US1] Write async concurrency test proving all 5 retrieval agents run concurrently via `asyncio.gather` (elapsed time < sum of per-agent delays) in `backend/tests/integration/test_swarm_parallel.py`
- [X] T021 [P] [US1] Write sequential execution test proving `Proponent` -> `Opponent` -> `Judge` strict order and handoff consumption in `backend/tests/integration/test_debate_sequential.py`
- [X] T022 [P] [US1] Write frontend tests for `IdeaInputForm` (`20–5000` char validation, starter presets, submit disabled state), `VerdictSummaryPanel`, and `RecommendationsPanel` (3 visible initially, **"Show 7 More Recommendations"** toggle expanding ranks 4–10, reset on new run) in `frontend/src/components/IdeaInputForm/IdeaInputForm.test.tsx`, `frontend/src/components/VerdictSummaryPanel/VerdictSummaryPanel.test.tsx`, and `frontend/src/components/RecommendationsPanel/RecommendationsPanel.test.tsx`

### Implementation for User Story 1

- [X] T023 [P] [US1] Create `RetrievalConnector` protocol, query keyword extractor, and HTML/text sanitizer in `backend/app/services/retrieval/base.py`
- [X] T024 [P] [US1] Implement GitHub REST Search connector (`GITHUB`) with optional `GITHUB_TOKEN` auth in `backend/app/services/retrieval/github.py`
- [X] T025 [P] [US1] Implement concurrent arXiv Atom XML + Semantic Scholar Graph connector (`ACADEMIC`) in `backend/app/services/retrieval/academic.py`
- [X] T026 [P] [US1] Implement CAPTCHA-free Google Scholar connector (`GOOGLE_SCHOLAR`) using OpenAlex Works API (student papers, theses, dissertations) + optional Serper/Tavily fallback in `backend/app/services/retrieval/google_scholar.py`
- [X] T027 [P] [US1] Implement Patent connector (`PATENT`) using PatentsView v1 (`PATENTSVIEW_API_KEY`) with free Google Patents DuckDuckGo fallback in `backend/app/services/retrieval/patent.py`
- [X] T028 [P] [US1] Implement Market/News connector (`MARKET_NEWS`) using Tavily Search API (`TAVILY_API_KEY`) with free DuckDuckGo + HN Algolia fallback in `backend/app/services/retrieval/market_news.py`
- [X] T029 [US1] Implement 5-agent `asyncio.gather` parallel Retrieval Swarm with per-agent `asyncio.wait_for` timeout and deduplicated descending aggregation in `backend/app/services/retrieval/swarm.py` (depends on T023–T028)
- [X] T030 [P] [US1] Implement `Proponent` agent (`role="PROPONENT"`) in `backend/app/services/debate/proponent.py`
- [X] T031 [US1] Implement `Opponent` agent (`role="OPPONENT"`, consumes `ProponentArgument`) in `backend/app/services/debate/opponent.py` (depends on T030)
- [X] T032 [US1] Implement `Judge` agent (`role="JUDGE"`, outputs bounded similarity, rating, `ALREADY_SOLVED`/`UNSOLVED`, descending `matchedItems`, and 10 ranked recommendations `1..10`) in `backend/app/services/debate/judge.py` (depends on T031)
- [X] T033 [US1] Implement sequential `DebateEngine` orchestrator (`Proponent` -> `Opponent` -> `Judge`) and background run runner in `backend/app/services/debate/engine.py` (depends on T029–T032)
- [X] T034 [US1] Implement `POST /api/v1/validations` (with `Idempotency-Key` support) and `GET /api/v1/validations/{validationId}` endpoints in `backend/app/api/v1/validations.py` (depends on T013, T033)
- [X] T035 [P] [US1] Implement `IdeaInputForm` (`20–5000` char validation, starter prompt chips, focus area input, accessible inline validation) in `frontend/src/components/IdeaInputForm/IdeaInputForm.tsx`
- [X] T036 [P] [US1] Implement `VerdictSummaryPanel` (`ALREADY_SOLVED`/`UNSOLVED` icon+text badge, `0–100%` `role="progressbar"`, `1–10` tabular rating, rationale) in `frontend/src/components/VerdictSummaryPanel/VerdictSummaryPanel.tsx`
- [X] T037 [P] [US1] Implement `RecommendationsPanel` rendering ranks `1–3` immediately with **"Show 7 More Recommendations"** (`aria-expanded`) toggle and `emil-design-eng` GPU-only staggered reveal for ranks `4–10` in `frontend/src/components/RecommendationsPanel/RecommendationsPanel.tsx`
- [X] T038 [US1] Implement `use-validation-run.ts` state hook (submit + poll/run lifecycle + reset progressive disclosure on new run) and `ValidationWorkbench.tsx` wired into `frontend/src/app/page.tsx` (depends on T035–T037)

**Checkpoint**: User Story 1 (MVP) is complete and independently testable end-to-end.

---

## Phase 4: User Story 2 - Inspect Ranked Prior-Art Matches Across All Five Domains (Priority: P2)

**Goal**: Present all matched repositories, arXiv/Semantic Scholar papers, Google Scholar theses/publications, patents, and market/news precedents ordered descending by similarity score, filterable across all 5 source domains with clickable references and honest empty-domain indicators.

**Independent Test**: Inspect `GET /api/v1/validations/{validationId}?domain=...&page=1&pageSize=20` and interact with the `PriorArtList` domain tabs (`All`, `GitHub`, `Academic`, `Google Scholar`, `Patent`, `Market/News`) to confirm descending sort order, domain icons/identifiers, and "no close matches found" messaging when a domain is empty.

### Tests for User Story 2

- [X] T039 [P] [US2] Write `respx`-mocked unit tests for all 5 retrieval connectors (verifying untrusted payload sanitization, score normalization, Google Scholar OpenAlex/Serper fallback, and empty-result handling) in `backend/tests/unit/test_connectors.py`
- [X] T040 [P] [US2] Write frontend tests for `PriorArtList` (descending similarity order, 5-domain WAI-ARIA `tablist` keyboard arrow navigation, external link attributes, empty-domain messaging) in `frontend/src/components/PriorArtList/PriorArtList.test.tsx`

### Implementation for User Story 2

- [X] T041 [US2] Add `domain` filtering, pagination (`page`, `pageSize`, `matchedItemsPagination`), and deterministic cross-source canonical deduplication in `backend/app/api/v1/validations.py` and `backend/app/services/retrieval/swarm.py`
- [X] T042 [US2] Implement `PriorArtList` component with WAI-ARIA APG `role="tablist"` (instant keyboard tab switching per `emil-design-eng`, zero transition delay), 5 domain badges with Lucide icons, canonical identifier links, overlap reason, and empty-domain notice in `frontend/src/components/PriorArtList/PriorArtList.tsx`
- [X] T043 [US2] Integrate `PriorArtList` with `ValidationWorkbench` and `use-validation-run.ts` pagination/domain filter state in `frontend/src/components/ValidationWorkbench/ValidationWorkbench.tsx`

**Checkpoint**: User Stories 1 and 2 work independently and together.

---

## Phase 5: User Story 3 - Review Adversarial Debate Reasoning (Priority: P3)

**Goal**: Provide a structured, inspectable view of the sequential `Proponent`, `Opponent`, and `Judge` outputs showing evidence citations, Opponent's explicit rebuttal to Proponent, duplicate project flags, and Judge synthesis.

**Independent Test**: Switch between `Proponent`, `Opponent`, and `Judge` tabs in `DebatePanel` and verify distinct attributed content, Opponent rebuttal to Proponent claims, cited evidence tags, and Judge synthesis referencing both sides.

### Tests for User Story 3

- [X] T044 [P] [US3] Write frontend tests for `DebatePanel` (WAI-ARIA APG `tablist` keyboard navigation, sequential `Proponent` -> `Opponent` -> `Judge` sections, rebuttal & duplicate-project rendering) in `frontend/src/components/DebatePanel/DebatePanel.test.tsx`

### Implementation for User Story 3

- [X] T045 [US3] Refine debate prompt builders and evidence-ID citation validation so `Proponent`, `Opponent`, and `Judge` reference valid `evidenceId` entries and `Opponent` directly rebuts `Proponent` in `backend/app/services/debate/proponent.py`, `backend/app/services/debate/opponent.py`, and `backend/app/services/debate/judge.py`
- [X] T046 [US3] Implement `DebatePanel` component (`role="tablist"` for Proponent / Opponent / Judge Synthesis, evidence citation chips, saturation signals, duplicate project callouts) in `frontend/src/components/DebatePanel/DebatePanel.tsx`
- [X] T047 [US3] Integrate `DebatePanel` into `ValidationWorkbench` in `frontend/src/components/ValidationWorkbench/ValidationWorkbench.tsx`

**Checkpoint**: User Stories 1, 2, and 3 all work independently.

---

## Phase 6: User Story 4 - Experience Interactive Animated AI Character Progress & Recover From Source Failures (Priority: P4)

**Goal**: Stream live per-agent and per-debate-stage progress over SSE to drive the interactive custom SVG + Motion character stage (Stage 1 AI Scout inspecting 5 sources -> Stage 2 Proponent, Opponent, Judge characters) and handle upstream partial failures or critical errors gracefully without losing user input.

**Independent Test**: Run a validation and observe live SSE updates animating the Stage 1 AI Scout across all 5 sources and transitioning to Stage 2 Proponent -> Opponent -> Judge characters; simulate 1 failing retrieval agent and verify partial-coverage warning renders while the verdict completes; verify reduced-motion mode disables orbital/positional transforms.

### Tests for User Story 4

- [X] T048 [P] [US4] Write integration tests for `GET /api/v1/validations/{validationId}/events` SSE history replay + live streaming and 1-of-5 retrieval failure isolation (`hasPartialFailures=True`, `failedDomains` populated) in `backend/tests/integration/test_sse_and_resilience.py`
- [X] T049 [P] [US4] Write frontend tests for `AgentStageCanvas` (Stage 1 5-scout live updates & interactive node selection, Stage 2 debate character transitions, `useReducedMotion()` behavior) and partial-coverage/retry error recovery in `frontend/src/components/AgentStageCanvas/AgentStageCanvas.test.tsx`

### Implementation for User Story 4

- [X] T050 [US4] Implement `GET /api/v1/validations/{validationId}/events` SSE streaming endpoint with history replay, 15s keepalive heartbeats, and `X-Accel-Buffering: no` headers in `backend/app/api/v1/validations.py`
- [X] T051 [US4] Emit granular `AGENT_STARTED`, `AGENT_COMPLETED` (with `highlightTitle`), `DEBATE_STAGE_STARTED`, `DEBATE_PROPONENT_COMPLETED`, `DEBATE_OPPONENT_COMPLETED`, `VALIDATION_COMPLETED`, and `VALIDATION_FAILED` events from `backend/app/services/retrieval/swarm.py` and `backend/app/services/debate/engine.py`
- [X] T052 [P] [US4] Implement custom SVG Stage 1 AI Scout + 5 interactive source nodes (`GITHUB`, `ACADEMIC`, `GOOGLE_SCHOLAR`, `PATENT`, `MARKET_NEWS`) using `motion` springs (`scale(0.95)` entry, GPU-only transforms, hover/focus/click inspection) in `frontend/src/components/AgentStageCanvas/ScoutSvgStage.tsx`
- [X] T053 [P] [US4] Implement custom SVG Stage 2 Debate Trio (`Proponent`, `Opponent`, `Judge` characters with speaker spotlight & completed thesis previews) in `frontend/src/components/AgentStageCanvas/DebateSvgStage.tsx`
- [X] T054 [US4] Implement `AgentStageCanvas` (blur-assisted Stage 1 -> Stage 2 crossfade, `useReducedMotion()` support) in `frontend/src/components/AgentStageCanvas/AgentStageCanvas.tsx` and accessible `PipelineStatusBar` (`aria-live="polite"`) in `frontend/src/components/PipelineStatusBar/PipelineStatusBar.tsx` (depends on T052, T053)
- [X] T055 [US4] Connect `EventSource` SSE stream (with automatic polling fallback), partial-coverage warning banner (`failedDomains`), loading skeletons (`aria-busy="true"`), and input-preserving error retry in `frontend/src/components/ValidationWorkbench/use-validation-run.ts` and `frontend/src/components/ValidationWorkbench/ValidationWorkbench.tsx`

**Checkpoint**: All 4 user stories are independently functional, animated, resilient, and accessible.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final verification across CI, security, accessibility, animation quality, and end-to-end quickstart validation.

- [X] T056 [P] Audit repository for zero hardcoded secrets, validate `backend/.env.example` & `frontend/.env.example` parity with `backend/app/core/config.py`, and verify `render.yaml` / `vercel.json` deployment settings
- [X] T057 [P] Verify every UI component stays under 200 lines, passes `emil-design-eng` review checklist (`--ease-out`, no `transition: all`, no `scale(0)`, `prefers-reduced-motion`, touch hover media query), and meets WCAG 2.1 AA across `320px`, `768px`, `1024px`, and `1440px`
- [ ] T058 Run full backend `pytest` + `ruff` and frontend `npm run typecheck`, `npm run lint`, `npm test`, and end-to-end validation scenarios in `specs/001-idea-validator/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — starts immediately.
- **Foundational (Phase 2)**: Depends on Phase 1 — **blocks all User Stories (Phases 3–6)**.
- **User Story 1 (Phase 3 - P1 🎯 MVP)**: Depends on Phase 2.
- **User Story 2 (Phase 4 - P2)**: Depends on Phase 2 (integrates with `ValidationWorkbench` and `swarm.py` from US1).
- **User Story 3 (Phase 5 - P3)**: Depends on Phase 2 (integrates with `ValidationWorkbench` and `debate/` from US1).
- **User Story 4 (Phase 6 - P4)**: Depends on Phase 2 (wires live SSE events into `swarm.py`, `engine.py`, and `use-validation-run.ts`).
- **Polish (Phase 7)**: Depends on Phases 3–6 completion.

### Parallel Opportunities

- **Phase 1**: `T002`, `T003`, `T004`, `T005` run in parallel after `T001`.
- **Phase 2**: `T007`–`T011` and `T015`–`T017` run in parallel alongside `T006` / `T012`–`T014`.
- **Phase 3 (US1)**:
  - All 5 test files (`T018`–`T022`) run in parallel.
  - All 5 retrieval connectors (`T024`–`T028`) run in parallel once `T023` defines `RetrievalConnector`.
  - Frontend components `T035`, `T036`, `T037` run in parallel while backend `T029`–`T034` progress.
- **Phase 4 (US2)** & **Phase 5 (US3)**: Can run in parallel after US1 core models/services exist.
- **Phase 6 (US4)**: `T048`, `T049`, `T052`, `T053` run in parallel.

---

## Parallel Example: User Story 1

```text
# Launch all US1 tests together first:
T018: backend/tests/contract/test_schemas.py
T019: backend/tests/contract/test_api_contract.py
T020: backend/tests/integration/test_swarm_parallel.py
T021: backend/tests/integration/test_debate_sequential.py
T022: frontend IdeaInputForm / VerdictSummaryPanel / RecommendationsPanel tests

# Launch all 5 retrieval connectors in parallel after T023:
T024: backend/app/services/retrieval/github.py
T025: backend/app/services/retrieval/academic.py
T026: backend/app/services/retrieval/google_scholar.py
T027: backend/app/services/retrieval/patent.py
T028: backend/app/services/retrieval/market_news.py

# Launch US1 frontend presentation components in parallel:
T035: frontend/src/components/IdeaInputForm/IdeaInputForm.tsx
T036: frontend/src/components/VerdictSummaryPanel/VerdictSummaryPanel.tsx
T037: frontend/src/components/RecommendationsPanel/RecommendationsPanel.tsx
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) + Phase 2 (Foundational).
2. Complete Phase 3 (User Story 1: 5 parallel retrieval connectors, sequential Proponent/Opponent/Judge debate, Verdict summary, top 3 + "Show 7 More Recommendations" toggle).
3. **STOP and VALIDATE**: Run `pytest` and `vitest` to verify MVP end-to-end before adding US2/US3/US4 polish.

### Incremental Delivery

1. **Setup + Foundational** -> Shared Pydantic/TypeScript contracts & design tokens ready.
2. **US1 (P1 🎯 MVP)** -> End-to-end validation + 10 expandable recommendations.
3. **US2 (P2)** -> 5-domain filterable & paginated prior-art explorer.
4. **US3 (P3)** -> Adversarial debate reasoning tabs (`Proponent` / `Opponent` / `Judge`).
5. **US4 (P4)** -> Real-time SSE streaming + custom SVG/Motion AI Scout & Debate Character stage + partial failure resilience.
6. **Polish (Phase 7)** -> Security, responsive/a11y, motion finish-gate, and CI pass.

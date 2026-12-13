# Implementation Plan: SynthetixAI Multi-Agent Idea Validator

**Branch**: `001-idea-validator` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-idea-validator/spec.md`

## Summary

SynthetixAI is a decoupled web application consisting of a **Next.js (App Router) + TypeScript + Tailwind CSS + Lucide icons + Motion (`framer-motion`) + custom SVG characters** dashboard (Vercel) and a **Python 3.12+ FastAPI + `httpx` + Pydantic v2** multi-agent orchestration service (Render). When a user submits a problem statement, the backend dispatches a **5-agent async parallel Retrieval Swarm** (`GitHub`, `Academic` [arXiv + Semantic Scholar], `Google Scholar` [OpenAlex + optional Serper/Tavily scholarly search, avoiding CAPTCHA blocks], `Patent` [PatentsView v1 with free Google Patents fallback], and `Market/News` [Tavily with free DuckDuckGo + HN Algolia fallback]) and then executes a **3-agent sequential Adversarial Debate Engine** (`Proponent` -> `Opponent` -> `Judge`) via Google Gemini (`google-genai`) or OpenAI (`openai`) structured outputs. The backend streams real-time per-agent and per-debate-stage events over **Server-Sent Events (SSE)** to drive an interactive two-stage animated character UI, and returns strictly validated Pydantic results including **10 ranked actionable recommendations** (top 3 displayed immediately with a **"Show 7 More Recommendations"** toggle).

## Technical Context

**Language/Version**: Python 3.12+ (Backend), TypeScript 5.x + Node.js 20+ (Frontend)
**Primary Dependencies**:
- *Backend*: `fastapi`, `uvicorn[standard]`, `httpx`, `pydantic>=2.9`, `pydantic-settings`, `google-genai`, `openai`, `ddgs`
- *Frontend*: `next` (App Router), `react`, `tailwindcss`, `lucide-react`, `motion` (Framer Motion)
**Storage**: In-memory TTL run store (`asyncio.Lock`-protected for run state, SSE event history buffer, and atomic `Idempotency-Key` tracking; single-session stateless v1 per spec assumptions)
**Testing**:
- *Backend*: `pytest`, `pytest-asyncio`, `respx` (async `httpx` mocking), `httpx.AsyncClient(ASGITransport)`
- *Frontend*: `vitest`, `@testing-library/react`, `tsc --noEmit`, `eslint`
**Target Platform**: Linux container / Python runtime on **Render** (Backend) and **Vercel** (Frontend), versioned in **GitHub**
**Project Type**: Decoupled web application (`backend/` + `frontend/`)
**Performance Goals**: 5-agent parallel retrieval capped by per-agent timeout (`12s`), end-to-end validation under `45s` under normal upstream latency; SSE stage transitions delivered `<150ms` after each agent/stage completes; UI transitions GPU-composited (`transform`/`opacity`) at `<= 250ms`
**Constraints**:
- Zero hardcoded secrets; all API keys and provider settings loaded from environment variables
- CAPTCHA-safe retrieval (Google Scholar uses OpenAlex + optional Serper/Tavily rather than scraping `scholar.google.com` HTML)
- Strict Pydantic v2 validation at every external boundary (HTTP ingress, third-party retrieval connectors, LLM structured outputs)
- Unified `APIError` JSON envelope across all backend error handlers
- WCAG 2.1 AA accessibility, `prefers-reduced-motion` compliance, and `emil-design-eng` + `frontend-ui-engineering` discipline
**Scale/Scope**: Public hackathon/builder validation dashboard; ~5–8 matched items per retrieval domain (~25–40 raw candidates ranked per validation run), 10 ranked recommendations per verdict

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate Requirement | Pre-Design | Post-Design |
|---|---|---|---|
| **I. Decoupled Stack & Deployment Architecture** | Next.js (App Router) + Tailwind CSS on Vercel; Python FastAPI on Render; GitHub repo | PASS | PASS (`frontend/` + `backend/` + `render.yaml` / `vercel.json`) |
| **II. Strict Pydantic Schema Contracts (NON-NEGOTIABLE)** | All agent inputs, handoffs, and outputs validated with strict Pydantic models | PASS | PASS (`ConfigDict(strict=True)` + 5-agent & 10-recommendation invariants in [data-model.md](./data-model.md)) |
| **III. Hybrid Agent Execution Model** | Concurrent async retrieval swarm + strict sequential `Proponent` -> `Opponent` -> `Judge` debate | **AMENDMENT NEEDED** *(v1.0.0 names 4 retrieval agents; spec upgraded to 5)* | **JUSTIFIED** (see Complexity Tracking; recommend `/speckit-constitution` v1.1.0 update) |
| **IV. Environment-Driven Secrets Management (NON-NEGOTIABLE)** | Zero hardcoded keys; `.env.example` placeholders only; `.env` git-ignored | PASS | PASS (`pydantic-settings` `BaseSettings` + `.env.example`) |
| **V. Contract & Execution Verification** | Automated tests for schema validation, parallel dispatch, and sequential order | PASS | PASS (pytest suite for 5-agent parallel gather, SSE stream, 10-rec schema, sequential debate + Vitest UI suite) |

## Project Structure

### Documentation (this feature)

```text
specs/001-idea-validator/
├── plan.md                      # This file (/speckit-plan output)
├── research.md                  # Phase 0 architecture & 5-connector decisions
├── data-model.md                # Phase 1 strict Pydantic v2 models (5 agents, 10 recommendations)
├── quickstart.md                # Phase 1 setup & end-to-end validation scenarios
├── contracts/
│   ├── openapi.yaml             # REST + SSE OpenAPI 3.1 contract
│   ├── types.ts                 # Shared TypeScript interfaces & SSE discriminated unions
│   └── ui-contract.md           # Design system, SVG/Motion character stage, & WCAG 2.1 AA contract
└── tasks.md                     # Phase 2 output (/speckit-tasks command - not created here)
```

### Source Code (repository root)

```text
.github/
└── workflows/
    └── ci.yml                   # Backend pytest + Frontend typecheck/lint/test CI

backend/
├── pyproject.toml               # Python 3.12+ dependencies & pytest config
├── .env.example                 # Documented environment variable placeholders
├── render.yaml                  # Render web service deployment config
├── app/
│   ├── main.py                  # FastAPI app factory, CORS, unified APIError handlers
│   ├── core/
│   │   ├── config.py            # pydantic-settings Env config (no hardcoded keys)
│   │   └── errors.py            # Domain exceptions & unified APIError response helpers
│   ├── schemas/
│   │   ├── common.py            # Enums (5 SourceDomains), PaginationMeta, APIErrorDetail, CamelModel base
│   │   ├── retrieval.py         # RetrievedEvidenceItem, AgentRetrievalSummary, RetrievalSwarmResult
│   │   ├── events.py            # Typed SSE progress event union models
│   │   └── validation.py        # ValidationCreateInput, Proponent/Opponent/Verdict (10 recs), ValidationReport
│   ├── services/
│   │   ├── llm/
│   │   │   ├── base.py          # Provider-agnostic LLMClient protocol
│   │   │   ├── gemini_client.py # google-genai async structured output client
│   │   │   └── openai_client.py # openai async structured output client
│   │   ├── retrieval/
│   │   │   ├── base.py          # Base RetrievalConnector protocol & query sanitizer
│   │   │   ├── github.py        # GitHub REST search connector
│   │   │   ├── academic.py      # arXiv + Semantic Scholar concurrent connector
│   │   │   ├── google_scholar.py# OpenAlex + optional Serper/Tavily scholarly connector (CAPTCHA-free)
│   │   │   ├── patent.py        # PatentsView v1 + free Google Patents fallback connector
│   │   │   ├── market_news.py   # Tavily + free DuckDuckGo/HN Algolia fallback connector
│   │   │   └── swarm.py         # 5-agent asyncio.gather parallel swarm + live event emission
│   │   ├── debate/
│   │   │   ├── proponent.py     # Stage 1: Proponent agent
│   │   │   ├── opponent.py      # Stage 2: Opponent agent (consumes Proponent)
│   │   │   ├── judge.py         # Stage 3: Judge agent (outputs verdict + 10 ranked recs)
│   │   │   └── engine.py        # Sequential Proponent -> Opponent -> Judge orchestrator + SSE events
│   │   └── validation_store.py  # In-memory TTL store, SSE queue + replay buffer, atomic Idempotency-Key
│   └── api/
│       └── v1/
│           ├── health.py        # GET /api/v1/health
│           └── validations.py   # POST /validations, GET /validations/{id}, GET /validations/{id}/events (SSE)
└── tests/
    ├── contract/
    │   ├── test_schemas.py      # Strict Pydantic bounds (5 agents, 10 recs 1..10, camelCase aliases)
    │   └── test_api_contract.py # Unified error format, SSE replay/stream, idempotency 409/422, pagination
    ├── integration/
    │   ├── test_swarm_parallel.py      # Verifies 5-agent concurrent execution & partial failure isolation
    │   └── test_debate_sequential.py   # Verifies Proponent -> Opponent -> Judge ordering
    └── unit/
        └── test_connectors.py   # respx-mocked GitHub, arXiv/S2, OpenAlex/Serper, Patent, Market/News

frontend/
├── package.json                 # Next.js App Router, Tailwind CSS, lucide-react, motion, Vitest
├── tsconfig.json
├── next.config.ts
├── vercel.json                  # Vercel deployment settings
├── .env.example                 # NEXT_PUBLIC_API_BASE_URL placeholder
├── src/
│   ├── app/
│   │   ├── layout.tsx           # Root metadata, MotionConfig reducedMotion="user", semantic styling
│   │   ├── page.tsx             # SynthetixAI dashboard page
│   │   └── globals.css          # Tailwind CSS + semantic color & Emil ease-out/in-out tokens
│   ├── lib/
│   │   └── api/
│   │       ├── types.ts         # Contract types matching specs/001-idea-validator/contracts/types.ts
│   │       └── client.ts        # Typed fetch + boundary validation + EventSource SSE client + poll fallback
│   └── components/
│       ├── ui/                  # Composable Card, Badge, tactile Button (scale 0.97 active)
│       ├── IdeaInputForm/       # Problem statement form, char count, starter prompts
│       ├── AgentStageCanvas/    # Interactive animated SVG + Motion Stage 1 (5 scouts) & Stage 2 (3 judges)
│       ├── PipelineStatusBar/   # Accessible live text/icon status strip synced with SSE
│       ├── VerdictSummaryPanel/ # Solved/Unsolved verdict, 0-100% similarity, 1-10 rating
│       ├── RecommendationsPanel/# Top 3 immediate + "Show 7 More Recommendations" toggle (ranks 4-10)
│       ├── PriorArtList/        # 5-domain APG tablist + descending ranked evidence
│       ├── DebatePanel/         # APG tablist for Proponent / Opponent / Judge synthesis
│       └── ValidationWorkbench/ # Container + use-validation-run.ts hook + error/empty/skeleton states
└── tests/                       # Component, progressive-disclosure, reduced-motion & a11y tests
```

**Structure Decision**: Decoupled two-directory monorepo (`backend/` + `frontend/`) plus `.github/workflows/ci.yml` and deployment manifests (`render.yaml`, `vercel.json`), cleanly implementing the upgraded 5-agent SSE architecture.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| **Constitution Principle III count (`4` -> `5` retrieval agents)** | Updated [spec.md](./spec.md) adds a dedicated **Google Scholar Agent** (`GOOGLE_SCHOLAR`) to cover student papers, theses, and scholarly publications alongside GitHub, Academic, Patent, and Market/News. It preserves Principle III's core invariant (all retrieval agents execute concurrently via `asyncio`; all 3 debate agents execute strictly sequentially). | Merging Google Scholar into `Academic` would hide scholarly thesis coverage and fail user requirement (1) for 5 distinct parallel agents. Recommend minor amendment to `.specify/memory/constitution.md` (`v1.0.0` -> `v1.1.0`) via `/speckit-constitution`. |

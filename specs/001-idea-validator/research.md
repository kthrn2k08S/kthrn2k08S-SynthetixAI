# Research & Architecture Decisions: SynthetixAI Multi-Agent Idea Validator

**Feature**: `001-idea-validator` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

## 1. Backend Runtime & LLM Provider Abstraction

- **Decision**: Python 3.12+ with FastAPI, `httpx.AsyncClient` (shared connection-pooled async HTTP client), Pydantic v2 (`ConfigDict(strict=True)` on domain models + explicit camelCase boundary serialization), and a provider-agnostic `LLMClient` interface supporting **Google Gemini (`google-genai` SDK)** and **OpenAI (`openai` SDK)** selected via `LLM_PROVIDER` (`gemini` default, or `openai`).
- **Rationale**:
  - `google-genai` (`client.aio.models.generate_content`) natively accepts Pydantic v2 models via `response_schema` + `response_mime_type="application/json"`, providing free/student-friendly Gemini Flash tiers (`GEMINI_API_KEY`) alongside strict structured output.
  - `openai` (`AsyncOpenAI` `.responses.parse` / `.beta.chat.completions.parse`) likewise enforces Pydantic v2 structured output (`OPENAI_API_KEY`).
  - Treating LLM output as untrusted external input and calling `Model.model_validate(...)` after parsing satisfies Constitution Principle II and `api-and-interface-design` boundary validation.
- **Alternatives Considered**:
  - *LangChain / CrewAI orchestration*: Rejected to avoid heavy framework magic and opaque prompt state; direct Python `asyncio` + typed Pydantic orchestration is simpler, faster, deterministic, and easier to unit test.

## 2. Retrieval Swarm Connectors (5 Parallel Async Agents)

All **5** retrieval agents run concurrently via `asyncio.gather(..., return_exceptions=True)` with per-agent `asyncio.wait_for(..., timeout=RETRIEVAL_TIMEOUT_SECONDS)` (default `12.0s`) and deterministic keyword-query extraction so external APIs receive concise search queries.

1. **Code Agent (`GitHubConnector` -> `GITHUB`)**
   - **Decision**: GitHub REST Search API (`GET https://api.github.com/search/repositories?q=...&sort=stars&order=desc&per_page=8`), using optional `GITHUB_TOKEN` bearer auth when configured.
   - **Rationale**: Works unauthenticated at 10 req/min (30 req/min authenticated) with rich repository metadata.

2. **Academic Agent (`AcademicConnector` -> `ACADEMIC`)**
   - **Decision**: Concurrent sub-queries inside the Academic Agent to **arXiv API** (`GET https://export.arxiv.org/api/query`, Atom XML parsed safely via `xml.etree.ElementTree`) and **Semantic Scholar Academic Graph API** (`GET https://api.semanticscholar.org/graph/v1/paper/search`, optional `SEMANTIC_SCHOLAR_API_KEY`), merged and deduplicated by normalized title/arXiv ID.
   - **Rationale**: Strong CS/STEM preprint + citation coverage on free public tiers.

3. **Google Scholar Agent (`GoogleScholarConnector` -> `GOOGLE_SCHOLAR`)**
   - **Decision**: Dedicated scholarly & student-thesis connector built around **OpenAlex Works API** (`GET https://api.openalex.org/works`, free/keyless, optional `OPENALEX_EMAIL` polite pool header; filters/queries scholarly articles, student theses, and dissertations via `type:dissertation|article|preprint`) **plus** optional **Serper Google Scholar API** (`POST https://google.serper.dev/scholar` when `SERPER_API_KEY` is configured) or **Tavily scholarly domain search** (`TAVILY_API_KEY` scoped to institutional repositories / scholarly indices).
   - **Rationale**: Directly scraping `scholar.google.com` HTML triggers aggressive CAPTCHAs and IP bans on cloud hosts like Render. Using OpenAlex (keyless, student-friendly, indexed with dissertations/theses/scholarly works) as the zero-key baseline and Serper/Tavily scholarly search when keys are provided avoids CAPTCHA blocks while covering student papers, theses, and scholarly publications.
   - **Alternatives Considered**: Direct scraping (`scholarly` / Playwright against `scholar.google.com`) — rejected due to anti-bot CAPTCHA failures and brittle HTML parsing.

4. **Patent Agent (`PatentConnector` -> `PATENT`)**
   - **Decision**: Tiered connector:
     - *Primary* (when `PATENTSVIEW_API_KEY` env var is set): PatentsView PatentSearch API v1 (`https://search.patentsview.org/api/v1/patent/` with `X-Api-Key` header).
     - *Free/Keyless Fallback* (when `PATENTSVIEW_API_KEY` is unset or rate-limited): DuckDuckGo scoped patent search (`site:patents.google.com`) via `ddgs` wrapped in `asyncio.to_thread`, extracting patent IDs, titles, snippets, and `https://patents.google.com/patent/...` URLs.
   - **Rationale**: PatentsView v1 requires an `X-Api-Key` tied to a verified USPTO ODP account; the zero-key Google Patents search fallback keeps the demo free out of the box.

5. **Market/News Agent (`MarketNewsConnector` -> `MARKET_NEWS`)**
   - **Decision**: Tiered connector:
     - *Primary* (when `TAVILY_API_KEY` is set): Tavily Search API (`POST https://api.tavily.com/search`) targeting tech news, startups, and hackathon winners (Devpost, Product Hunt, TechCrunch, HN).
     - *Free/Keyless Fallback* (when `TAVILY_API_KEY` is unset or rate-limited): DuckDuckGo search (`ddgs`) + Hacker News Algolia API (`https://hn.algolia.com/api/v1/search`, completely free/keyless).

## 3. Judge Output: 10 Ranked Recommendations & Similarity Scoring

- **Decision**: Judge Agent produces strictly validated `ValidationVerdict` containing `overallSimilarityPercentage` (`0–100`), `viabilityNoveltyRating` (`1–10`), `verdict` (`ALREADY_SOLVED | UNSOLVED`), descending-sorted `matchedItems`, and **exactly 10 ranked `ActionableRecommendation` items** (ranks `1` through `10` ordered by differentiation impact).
- **Rationale**: Providing 10 ranked recommendations gives builders deep strategic options while progressive disclosure (showing ranks 1–3 initially with a **"Show 7 More Recommendations"** toggle) preserves dashboard scannability.

## 4. Real-Time Server-Sent Events (SSE) Streaming Architecture

- **Decision**:
  - `POST /api/v1/validations` returns `202 Accepted` with `{ validationId, status, eventsUrl, resultUrl }` and supports atomic `Idempotency-Key` protection (`409` if in-flight, `422` if reused with different payload).
  - `GET /api/v1/validations/{validationId}/events` streams SSE (`text/event-stream` with `Cache-Control: no-cache`, `X-Accel-Buffering: no`, and 15s heartbeat comments) via per-run `asyncio.Queue` subscribers backed by an event history buffer so clients connecting slightly after `POST` immediately replay missed stage transitions before live events!
  - Emitted events drive the frontend's animated character stage in real time: `SWARM_STARTED`, `AGENT_STARTED`, `AGENT_COMPLETED` (for each of the 5 domains), `DEBATE_STAGE_STARTED` (`PROPONENT` -> `OPPONENT` -> `JUDGE`), `DEBATE_PROPONENT_COMPLETED`, `DEBATE_OPPONENT_COMPLETED`, `VALIDATION_COMPLETED`, and `VALIDATION_FAILED`.
  - `GET /api/v1/validations/{validationId}` provides full polling fallback and paginated `matchedItems`.

## 5. Frontend Design System, Custom SVG Characters & Motion Engineering (`frontend-ui-engineering` + `emil-design-eng`)

- **Decision**: Next.js (App Router) + TypeScript + Tailwind CSS + `lucide-react` + **`motion` (`framer-motion`)** + bespoke minimalist **custom SVG illustrations** for the Stage 1 AI Scout (inspecting 5 source nodes) and Stage 2 Debate Trio (Proponent, Opponent, Judge).
- **Design & Motion Engineering Rules**:
  - **Visual Restraint**: Analytical Research Workbench palette (`#F8FAFC` canvas, `#FFFFFF` surface, `#0F172A` ink, `#E2E8F0` `1px` borders, `#1D4ED8` cobalt accent, semantic amber/emerald/crimson badges paired with Lucide icons + text). No purple/indigo AI gradients, no heavy shadows, no `rounded-2xl` bloat.
  - **Custom SVG + Motion**:
    - Never animate from `scale(0)` — enter from `scale(0.95)` + `opacity: 0`.
    - Use `--ease-out: cubic-bezier(0.23, 1, 0.32, 1)` for entrances/toggles and `--ease-in-out: cubic-bezier(0.77, 0, 0.175, 1)` for stage morphing; never `ease-in`; never `transition: all`.
    - Hardware-accelerated `transform` & `opacity` only (no layout-thrashing width/height/margin animations during live streaming).
    - Button press feedback: `scale(0.97)` on `:active` (`140ms` ease-out); hover states gated behind `@media (hover: hover) and (pointer: fine)`.
    - Exit animations faster than enter animations (`200ms` exit vs `250ms` enter).
    - Short non-uniform stagger (`30–60ms`) when expanding the 7 additional recommendations; never animate keyboard-initiated tab switches.
    - Full `prefers-reduced-motion: reduce` / `useReducedMotion()` compliance: preserves opacity/status updates while disabling orbital/positional transforms.

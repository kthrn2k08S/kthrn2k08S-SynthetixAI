# Quickstart & Validation Guide: SynthetixAI

**Feature**: `001-idea-validator` | **Date**: 2026-12-12 | **Contracts**: [openapi.yaml](./contracts/openapi.yaml) | **Data Model**: [data-model.md](./data-model.md)

## 1. Prerequisites

- **Backend**: Python 3.12+, `uv` or `pip`
- **Frontend**: Node.js 20+ and `npm`
- **Environment Variables** (all loaded from env vars; never committed):
  - Backend (`backend/.env`, copied from `backend/.env.example`):
    - `LLM_PROVIDER` (`gemini` or `openai`, default `gemini`)
    - `GEMINI_API_KEY` (required when `LLM_PROVIDER=gemini`)
    - `OPENAI_API_KEY` (required when `LLM_PROVIDER=openai`)
    - `GITHUB_TOKEN` (optional; raises GitHub REST rate limit)
    - `SEMANTIC_SCHOLAR_API_KEY` (optional)
    - `OPENALEX_EMAIL` (optional polite pool email for Google Scholar / OpenAlex connector)
    - `SERPER_API_KEY` (optional; enables Google Scholar Serper fallback alongside OpenAlex)
    - `PATENTSVIEW_API_KEY` (optional; falls back to free Google Patents search when omitted)
    - `TAVILY_API_KEY` (optional; enhances Market/News and scholarly web search, falls back to DuckDuckGo + HN Algolia when omitted)
    - `CORS_ORIGINS` (e.g., `http://localhost:3000`)
  - Frontend (`frontend/.env.local`, copied from `frontend/.env.example`):
    - `NEXT_PUBLIC_API_BASE_URL` (e.g., `http://localhost:8000`)

## 2. Local Development Run Commands

### Backend (FastAPI + SSE)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

### Frontend (Next.js App Router + Motion + Tailwind)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` in your browser.

## 3. Automated Verification Commands

### Backend Tests (Pydantic strictness, 5-agent parallel swarm, SSE events, sequential debate)

```powershell
cd backend
pytest
```

### Frontend Type-Check, Lint & Component Tests

```powershell
cd frontend
npm run typecheck
npm run lint
npm test
```

## 4. End-to-End Validation Scenarios

1. **Happy Path + Animated Two-Stage Character Progress (US1 + US2 + US3 + US4)**:
   - Submit a 50+ character problem statement.
   - Observe the SSE-driven Stage 1 animated AI scout inspecting all **5** retrieval domains (`GITHUB`, `ACADEMIC`, `GOOGLE_SCHOLAR`, `PATENT`, `MARKET_NEWS`) in real time, followed by the Stage 2 transition to **Proponent** -> **Opponent** -> **Judge** characters.
   - Verify the final report renders `overallSimilarityPercentage` (`0–100`), `viabilityNoveltyRating` (`1–10`), `ALREADY_SOLVED` or `UNSOLVED`, descending `matchedItems` across all 5 domains, and **3 visible recommendations** with a **"Show 7 More Recommendations"** toggle revealing ranks `4–10`.
2. **Input Boundary Validation (FR-001)**:
   - Submit fewer than 20 characters (or whitespace-only) and verify inline validation blocks submission before network dispatch (and backend returns unified `APIErrorResponse` `422` if called directly).
3. **Partial Source Failure Resilience (US4 / FR-007)**:
   - Simulate timeout/error on 1 of the 5 retrieval connectors (e.g., `GOOGLE_SCHOLAR` or `PATENT`); verify the run completes with `retrieval.hasPartialFailures = true`, names the failed domain in `failedDomains`, and displays the partial-coverage banner without dropping results from the other 4 healthy agents.
4. **Reduced Motion & Progressive Disclosure Reset**:
   - Enable OS/browser `prefers-reduced-motion: reduce`; verify the character stage omits positional/orbital motion while preserving stage visibility.
   - Expand **"Show 7 More Recommendations"**, submit a second idea, and confirm the new report resets to showing only the top 3 initially.

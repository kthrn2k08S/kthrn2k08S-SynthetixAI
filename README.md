# SynthetixAI

<<<<<<< HEAD
SynthetixAI is a multi-agent problem statement and hackathon idea validator. Given a project proposal and optional domain track, it dispatches **5 parallel prior-art retrieval scouts** and then runs a **dynamic 3-round courtroom debate** (with Judge bench intervention, early-stop novelty gating, and rate-limit resilience) to produce a similarity score, novelty/viability rating, full courtroom transcript, prior-art explorer, and 10 ranked differentiation pivots.

## Architecture

### Stage 1: 5-Scout Async Parallel Retrieval Swarm (`backend/app/services/retrieval/`)
All 5 connectors execute concurrently via `asyncio.gather` with `60s` default timeouts, single timeout retry, URL normalization, HTML sanitization, and graceful partial-failure isolation:

| Scout Agent | Primary Sources | Fallback |
| --- | --- | --- |
| **Code Agent** (`github.py`) | GitHub REST Search API (`GITHUB_TOKEN` optional) | Broadened 2-term query on 0 hits |
| **Academic Agent** (`academic.py`) | arXiv API + Semantic Scholar Graph API | arXiv-only / headerless S2 |
| **Google Scholar Agent** (`google_scholar.py`) | Serper Scholar + OpenAlex (`mailto` polite pool) | Tavily scholarly search |
| **Patent Agent** (`patent.py`) | PatentsView v1 API (`PATENTSVIEW_API_KEY`) | DuckDuckGo `site:patents.google.com` |
| **Market / News Agent** (`market_news.py`) | Tavily Search (`TAVILY_API_KEY`) | HN Algolia + DuckDuckGo |

### Stage 2: Dynamic 3-Round Courtroom Debate (`backend/app/services/debate/`)
1. **Round 1 (Opening Statements):** Proponent argues feasibility and strengths (`PROPONENT`) -> Opponent cross-attacks saturation, flaws, and duplicates (`OPPONENT`).
2. **Bench Intervention (Judge):** Judge targets the biggest unresolved technical/market disagreement with 1-3 bench questions (`JudgeInterventionDraft`).
3. **Round 2 (Rebuttals):** Proponent answers Judge questions and counters Opponent -> Opponent counters Proponent's defense.
4. **Round 3 (Closings or Early Stop):** Judge checks `has_new_evidence` (`JudgeRoundCheckDraft`); if no new evidence IDs or materially fresh arguments emerged, stops early; otherwise runs Round 3 closing statements.
5. **Final Verdict:** Judge weighs the full transcript and retrieval evidence to emit `ValidationVerdict` (`UNSOLVED` / `ALREADY_SOLVED`), `overallSimilarityPercentage` (`0-100`), `viabilityNoveltyRating` (`1-10`), ordered `matchedItems`, and **10 ranked recommendations**.

### Resilience & Hardening
- **LLM Client Layer (`backend/app/services/llm/`):** OpenAI-compatible routing (Gemini OpenAI-compat, OpenAI, Groq/OpenRouter fallback via `FALLBACK_API_KEY` + `FALLBACK_BASE_URL`), `asyncio.Semaphore(1)` concurrency guard, `3` automatic 429 retries respecting `Retry-After` (`5s`, `10s`, `20s` fallback), `DEBATE_TURN_DELAY_SECONDS=3.0` inter-turn pacing, and graceful partial-debate fallback to the Judge on late-round 429s.
- **API & Security (`backend/app/core/`, `backend/app/services/`):** Strict Pydantic v2 `CamelModel` schemas (`extra="forbid"`), sanitized server error envelopes, sliding-window per-IP rate limiting on `POST /api/v1/validations`, bounded SHA-256 `(problemStatement, focusArea)` cache & store eviction, security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), and `^https?://` URL allowlisting.

### Frontend Workbench (`frontend/src/`)
- **Scrollable 3-Person Courtroom Chat (`DebatePanel.tsx`):** Proponent aligned right, Opponent aligned left, Judge centered with round dividers and hanging reply-to quotes (`Simple Explain` 10-second plain-English summary included).
- **Verdict Hero Card (`VerdictSummaryPanel.tsx`):** Status-tinted card with similarity `%` right in the verdict badge pill and crisp SVG radial meters.
- **History Sidebar & Export (`HistorySidebar.tsx`, `ExportReportMenu.tsx`):** `localStorage`-persisted validation runs with instant restore/delete, `+ New Validation`, Light/Dark theme tokens (`IBM Plex Sans` + `IBM Plex Mono`), and structured Markdown export (**Copy for AI** + **Download `.md`** including the full courtroom transcript).

## Local Development

### Backend (`Python 3.12+` / FastAPI)
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env   # Fill in GEMINI_API_KEY / optional keys
uvicorn app.main:app --reload --port 8000
```

Run backend lint and tests:
```bash
cd backend
ruff check app tests
pytest -v
```

### Frontend (`Node.js 20+` / Next.js 15)
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Run frontend checks:
```bash
cd frontend
npm run typecheck
npm run lint
npm test
npm run build
```

## Deployment

### Backend on Render (`backend/render.yaml`)
1. Create a Web Service connected to this repository with `rootDir: backend`.
2. Render picks up `backend/render.yaml` (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
3. Configure secrets in Render Environment Variables (`GEMINI_API_KEY`, optional `OPENAI_API_KEY`, `FALLBACK_API_KEY`, `FALLBACK_BASE_URL`, `GITHUB_TOKEN`, `TAVILY_API_KEY`, `PATENTSVIEW_API_KEY`, `SERPER_API_KEY`).
4. Set `CORS_ORIGINS` to your GitHub Pages origin, e.g. `https://kthrn2k08s.github.io` (and `http://localhost:3000` if testing locally).

### Frontend on GitHub Pages (`.github/workflows/deploy-pages.yml`)
1. In your GitHub repository **Settings -> Pages**, set **Source** to **GitHub Actions**.
2. In **Settings -> Secrets and variables -> Actions -> Variables**, add `NEXT_PUBLIC_API_BASE_URL` pointing to your deployed Render backend URL (for example, `https://synthetixai-backend.onrender.com`).
3. Push to `main` (or run the **Deploy Frontend to GitHub Pages** workflow manually). The workflow builds `frontend/` with `GITHUB_PAGES=true` (setting `output: "export"` and automatic `NEXT_PUBLIC_BASE_PATH` for project sites) and publishes `frontend/out/`.
=======
Multi-agent prior-art retrieval swarm and adversarial idea validation workbench.

SynthetixAI evaluates hackathon ideas and problem statements by dispatching 5 parallel research scouts and running a 3-round courtroom debate between a **Proponent**, **Opponent**, and **Judge** to produce a similarity score, viability rating, and 10 ranked differentiation pivots.

## Features

- **5-Scout Parallel Retrieval Swarm:** Concurrently searches GitHub repositories, Academic papers (arXiv / Semantic Scholar), Google Scholar (OpenAlex), Patents, and Market/News sources.
- **3-Round Adversarial Courtroom Debate:** Proponent (right) and Opponent (left) argue across opening statements, rebuttals, and closings with mid-debate Judge bench interventions, displayed in a scrollable courtroom chat transcript.
- **Verdict & Scoring:** Color-coded verdict badge with overall similarity percentage, viability score (`/10`), and 10 actionable differentiation recommendations.
- **Simple Explain Toggle:** Translates the debate and verdict into a concise, jargon-free summary.
- **Export Report (Markdown):** Copy an AI-ready Markdown prompt for Gemini, Claude, or ChatGPT, or download the full report as `.md`.
- **Local History Sidebar:** Stores past validation runs in `localStorage` for quick revisiting without re-running API calls.
- **Light & Dark Mode:** Warm paper-tinted light theme and grounded charcoal dark theme with `IBM Plex Sans` and `IBM Plex Mono`.

## Tech Stack

- **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS, Framer Motion
- **Backend:** Python, FastAPI, Pydantic, SSE streaming, httpx
- **LLM Routing:** Gemini OpenAI-compatible API (Proponent & Opponent) and Groq (`openai/gpt-oss-120b`, Judge)

## Architecture

1. **Stage 1 (Retrieval):** 5 parallel scouts query prior art with a 60s timeout and per-item schema resilience.
2. **Stage 2 (Debate):** Dynamic 3-round debate with turn pacing, automatic `429` retry backoff, and live SSE turn-by-turn streaming.
3. **Stage 3 (Synthesis):** Judge synthesizes the full transcript and cited evidence into a final ruling and 10 ranked pivots.

## Local Development

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.lock
cp .env.example .env
# Add your GEMINI_API_KEY and GROQ_API_KEY to backend/.env
uvicorn app.main:app --reload --port 8000
>>>>>>> 32393e8fa5530e8abc214385605fc4458f0349f8

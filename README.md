# SynthetixAI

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

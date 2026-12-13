# Frontend UI & Motion Contract: SynthetixAI Dashboard

**Feature**: `001-idea-validator` | **Date**: 2026-12-12 | **Spec**: [spec.md](../spec.md)

## 1. Visual Direction & Design Tokens (Anti-"AI Aesthetic" Contract)

- **Screen Job**: Enable builders to submit a problem statement, watch the 5-source parallel retrieval + 3-character sequential debate unfold with immediate visual clarity, and inspect novelty, prior art, and 10 ranked differentiation pivots (top 3 immediate + 7 expandable).
- **Palette (Semantic Tokens in Tailwind `@theme` / CSS Variables)**:
  - `--bg-canvas`: `#F8FAFC` (crisp light slate paper)
  - `--bg-surface`: `#FFFFFF` (panel/table surfaces)
  - `--bg-subtle`: `#F1F5F9` (secondary tabs, metadata strips)
  - `--border-default`: `#E2E8F0` (`1px` hairline structural separation—no heavy drop shadows)
  - `--text-primary`: `#0F172A` (high-contrast ink, ≥ 15:1 on surface)
  - `--text-secondary`: `#475569` (muted labels/metadata, ≥ 4.5:1 on surface)
  - `--accent-primary`: `#1D4ED8` (restrained cobalt blue for primary actions/links)
  - `--status-solved`: `#B45309` / `#FEF3C7` (amber warning badge + `AlertTriangle` Lucide icon)
  - `--status-unsolved`: `#047857` / `#D1FAE5` (emerald badge + `CheckCircle2` Lucide icon)
  - `--status-error`: `#B91C1C` / `#FEE2E2` (crimson error banner + `XCircle` Lucide icon)
- **Motion Tokens (`emil-design-eng` curves)**:
  - `--ease-out`: `cubic-bezier(0.23, 1, 0.32, 1)` (entrances, toggles, button releases)
  - `--ease-in-out`: `cubic-bezier(0.77, 0, 0.175, 1)` (on-screen character transitions)
- **Patterns Explicitly Rejected**:
  - Purple/indigo hero gradients or neon dark-mode glow cards.
  - Generic spinning loaders in place of the interactive character stage.
  - `transition: all`, `ease-in` curves, or `scale(0)` entry animations.
  - Color-only status indicators (every status badge pairs color + Lucide icon + text label).

## 2. Interactive Animated AI Character Stage (`AgentStageCanvas`)

Built with custom minimalist **SVG character illustrations**, **`motion` (`framer-motion`)** wrapped in `<MotionConfig reducedMotion="user">`, and **Lucide icons**:

### Stage 1: AI Scout & 5 Retrieval Nodes (`RETRIEVING`)
- **Characters**: A crisp custom SVG **AI Scout** character (magnifying lens + antenna beacon) positioned centrally or gliding via GPU-composited `transform` (`spring: { type: "spring", duration: 0.45, bounce: 0.15 }`) across **5 interactive source nodes**:
  1. `GITHUB` (`Code Agent` — GitHub Repositories)
  2. `ACADEMIC` (`Academic Agent` — arXiv & Semantic Scholar)
  3. `GOOGLE_SCHOLAR` (`Scholar Agent` — Student Papers & Theses)
  4. `PATENT` (`Patent Agent` — Prior-Art Patents)
  5. `MARKET_NEWS` (`Market/News Agent` — Startups & Hackathons)
- **Interactivity**: Clicking or keyboard-focusing any of the 5 scout nodes updates a live inspection readout showing `queryUsed`, live `status`, `matchCount`, `durationMs`, and `highlightTitle` received from SSE `AGENT_STARTED` / `AGENT_COMPLETED`.

### Stage 2: Proponent, Opponent & Judge Debate Trio (`DEBATING_*`)
- **Transition**: Stage 1 exits cleanly (`opacity: 0`, `scale: 0.96`, `200ms var(--ease-out)`) and Stage 2 enters (`scale: 0.96 -> 1`, `opacity: 0 -> 1`, `250ms var(--ease-out)`), with subtle `blur(2px)` bridge only during the crossfade.
- **Characters**: Three bespoke minimalist SVG avatars—**Proponent** (cobalt/emerald constructive shield), **Opponent** (amber critical magnifier), and **Judge** (ink/slate balanced scales)—rendered side-by-side:
  - Active speaker scales subtly (`1.03`) with animated speaking indicator; completed speakers show a verified check badge and clickable/focusable thesis preview; pending speakers remain dimmed (`opacity: 0.55`).
- **Reduced Motion (`useReducedMotion()`)**: Disables orbital/positional transforms while preserving crisp `opacity` and color/badge state transitions.

## 3. 10 Ranked Recommendations Progressive Disclosure (`RecommendationsPanel`)

- Renders **ranks 1–3 immediately** on completion with rank badge, title, concrete action, and differentiation impact.
- Renders a tactile toggle button below rank 3:
  - Collapsed label: **`Show 7 More Recommendations`** (`aria-expanded="false"`, `ChevronDown` Lucide icon)
  - Expanded label: **`Show Fewer Recommendations`** (`aria-expanded="true"`, `ChevronUp` Lucide icon)
  - Press micro-interaction: `:active { transform: scale(0.97) }` (`140ms var(--ease-out)`), hover gated by `@media (hover: hover) and (pointer: fine)`.
  - Newly revealed items (ranks 4–10) enter via GPU-composited `opacity` + `translateY(8px -> 0)` with short non-uniform stagger (`30–60ms` intervals, capped `<= 250ms`), never blocking interaction.
- Automatically resets to collapsed (top 3 only) whenever a new validation run starts.

## 4. Layout Hierarchy, Accessibility & Responsive Breakpoints

Tested across **320px**, **768px**, **1024px**, and **1440px**:
1. **Header (`h1`)** + **Submission Workbench (`IdeaInputForm`)** (`20–5000` chars, starter prompt chips, inline validation).
2. **Interactive Character Stage (`AgentStageCanvas`)** + **Live Pipeline Status Strip (`PipelineStatusBar`)** (`aria-live="polite"`).
3. **Partial Coverage Warning Banner** (shown when `retrieval.hasPartialFailures === true`, listing failed/timed-out domains among the 5 sources).
4. **Verdict Summary Strip (`VerdictSummaryPanel`)** (explicit `ALREADY_SOLVED` / `UNSOLVED` badge + icon, `0–100%` similarity `role="progressbar"`, `1–10` tabular rating).
5. **10 Ranked Differentiation Recommendations (`RecommendationsPanel`)** (top 3 immediate + `"Show 7 More Recommendations"` toggle).
6. **Ranked Prior-Art Matches (`PriorArtList`)** (WAI-ARIA APG `role="tablist"` across `All`, `GitHub`, `Academic`, `Google Scholar`, `Patent`, `Market/News` — instant snap on keyboard navigation with zero artificial delay).
7. **Adversarial Debate Breakdown (`DebatePanel`)** (WAI-ARIA APG `role="tablist"` for `Proponent`, `Opponent`, `Judge Synthesis`).

## 5. Component Boundaries (<200 LOC per file)

- `src/components/ui/` (`Card.tsx`, `Badge.tsx`, `Button.tsx`)
- `src/components/IdeaInputForm/` (`IdeaInputForm.tsx`, `IdeaInputForm.test.tsx`)
- `src/components/AgentStageCanvas/` (`AgentStageCanvas.tsx`, `ScoutSvgStage.tsx`, `DebateSvgStage.tsx`, `AgentStageCanvas.test.tsx`)
- `src/components/PipelineStatusBar/` (`PipelineStatusBar.tsx`)
- `src/components/VerdictSummaryPanel/` (`VerdictSummaryPanel.tsx`, `VerdictSummaryPanel.test.tsx`)
- `src/components/RecommendationsPanel/` (`RecommendationsPanel.tsx`, `RecommendationsPanel.test.tsx`)
- `src/components/PriorArtList/` (`PriorArtList.tsx`, `PriorArtList.test.tsx`)
- `src/components/DebatePanel/` (`DebatePanel.tsx`, `DebatePanel.test.tsx`)
- `src/components/ValidationWorkbench/` (`ValidationWorkbench.tsx`, `use-validation-run.ts`)

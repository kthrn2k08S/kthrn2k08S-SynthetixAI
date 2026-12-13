# Feature Specification: SynthetixAI Multi-Agent Idea Validator

**Feature Branch**: `001-idea-validator`

**Created**: 2026-12-12

**Updated**: 2026-12-12

**Status**: Draft

**Input**: User description: "Build SynthetixAI, a multi-agent problem statement and hackathon idea validator. Users enter a project idea or problem statement on the web dashboard. First, an async Retrieval Swarm runs 5 specialized agents in parallel: (1) Code Agent searching GitHub repositories, (2) Academic Agent searching arXiv and Semantic Scholar papers, (3) Google Scholar Agent searching student papers, theses, and scholarly publications, (4) Patent Agent searching prior art patents, and (5) Market/News Agent searching tech news, startups, and hackathon winners. Second, an Adversarial Debate Engine runs 3 agents sequentially: (1) Proponent Agent arguing feasibility and strengths, (2) Opponent Agent hunting for flaws, saturation, and duplicate projects, and (3) Judge Agent evaluating all retrieved evidence and debate arguments to output an overall similarity percentage (0-100%), a viability/novelty rating (1-10), an ordered list of matched repositories/papers/patents with individual similarity scores, a clear verdict if the problem is already solved or unsolved, and 10 ranked actionable recommendations to make the idea unique (displaying the top 3 immediately with a 'Show 7 More Recommendations' toggle button). During execution, display an interactive animated AI character progress stage transitioning from an AI scout inspecting all 5 sources during Stage 1 to Proponent, Opponent, and Judge characters deliberating during Stage 2."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit Problem Statement and Receive Validation Verdict (Priority: P1)

A hackathon participant, founder, or researcher opens the SynthetixAI web dashboard, enters a project idea or problem statement, and initiates validation. The system runs a parallel evidence-gathering sweep across five specialized domains—code repositories, academic papers, Google Scholar student papers/theses/scholarly publications, patents, and market/news—passes the combined findings through a sequential three-perspective evaluation (Proponent, Opponent, Judge), and displays a consolidated validation report containing an overall similarity percentage (0–100%), a viability/novelty rating (1–10), a clear Solved vs. Unsolved verdict, and 10 ranked actionable recommendations to make the idea unique, with the top 3 shown immediately and the remaining 7 accessible via a **"Show 7 More Recommendations"** toggle button.

**Why this priority**: This is the core end-to-end value proposition of SynthetixAI—turning an unvalidated idea into a structured novelty, feasibility, and differentiation decision in a single uncluttered workflow.

**Independent Test**: Submit a well-formed project idea on the dashboard and verify that the system completes 5-source parallel retrieval and sequential evaluation, returning a bounded similarity percentage (0–100%), a viability/novelty rating (1–10), a clear Solved/Unsolved verdict, and 10 ranked differentiation recommendations where only the top 3 render initially until the user clicks "Show 7 More Recommendations".

**Acceptance Scenarios**:

1. **Given** a user is on the SynthetixAI dashboard with an empty submission form, **When** they enter a valid problem statement or project idea and submit it, **Then** the system executes parallel retrieval across all five specialized domains followed by sequential Proponent, Opponent, and Judge evaluation and displays the final validation summary.
2. **Given** the Judge evaluation completes, **When** the validation report renders, **Then** it displays an overall similarity percentage between 0 and 100 inclusive, a viability/novelty rating between 1 and 10 inclusive, an explicit verdict stating whether the problem is already solved or unsolved, and the top 3 ranked actionable recommendations immediately visible.
3. **Given** the top 3 recommendations are visible on the dashboard, **When** the user clicks the **"Show 7 More Recommendations"** toggle button, **Then** recommendations ranked 4 through 10 expand into view (and can be collapsed back to the top 3 via the same toggle).
4. **Given** a user submits an empty, whitespace-only, or overly brief input, **When** they attempt to start validation, **Then** the dashboard blocks submission and displays clear inline guidance explaining the minimum input required.

---

### User Story 2 - Inspect Ranked Prior-Art Matches Across All Five Domains (Priority: P2)

After a validation completes, the user wants to verify why their idea received its similarity score and see what already exists. They browse an ordered list of matched repositories, arXiv/Semantic Scholar papers, Google Scholar student papers and theses, patents, and market/startup/hackathon precedents, each labeled with its source category, individual similarity score, key summary, and direct reference so they can explore existing work firsthand.

**Why this priority**: Users will not trust a similarity percentage or "already solved" verdict without transparent, inspectable evidence showing the closest existing projects, scholarly theses, papers, and patents.

**Independent Test**: Run a validation on a known concept (e.g., an AI code-review assistant) and verify that matched items from GitHub, Academic (arXiv/Semantic Scholar), Google Scholar, Patent, and Market/News sources appear ordered from highest to lowest individual similarity score with source attribution and reference links or identifiers.

**Acceptance Scenarios**:

1. **Given** a completed validation with prior-art findings, **When** the user views the matched evidence section, **Then** matched repositories, academic papers, Google Scholar publications/theses, patents, and market/news items are presented in descending order by individual similarity score (0–100%).
2. **Given** each matched item in the ordered list, **When** the user inspects an entry, **Then** it displays the item title, source domain (GitHub, Academic, Google Scholar, Patent, or Market/News), individual similarity score, a concise relevance summary, and a clickable URL or canonical identifier (such as repository link, paper ID, thesis URL, or patent number).
3. **Given** one or more domains find no relevant prior art for a highly novel query, **When** the evidence list is rendered, **Then** the system explicitly indicates "no close matches found" for those domains without failing or fabricating entries.

---

### User Story 3 - Review Adversarial Debate Reasoning (Priority: P3)

To understand the trade-offs behind the Judge's verdict and 10 recommendations, the user reads the structured reasoning produced by the three sequential debate agents: the Proponent's case for feasibility and strengths, the Opponent's critique covering technical flaws, market saturation, and duplicate projects, and the Judge's synthesis explaining how the evidence and arguments determined the final scores.

**Why this priority**: Reviewing the pro/con debate helps builders refine their pitch, anticipate investor or hackathon-judge objections, and understand the reasoning behind the prioritization of the 10 differentiation recommendations.

**Independent Test**: Inspect a completed validation output and verify that separate, clearly attributed outputs exist for Proponent, Opponent, and Judge, and that Opponent explicitly addresses points raised by Proponent while Judge references both arguments and retrieved evidence.

**Acceptance Scenarios**:

1. **Given** a completed validation report, **When** the user views the debate breakdown, **Then** they can read distinct, labeled sections for the Proponent, Opponent, and Judge stages in sequential order.
2. **Given** the Opponent stage output, **When** the user reviews it, **Then** it cites specific weaknesses, saturation signals, or duplicate projects grounded in the retrieved evidence and directly challenges the Proponent's claims.
3. **Given** the Judge stage output, **When** the user reviews it, **Then** it explains how both sides of the debate and the retrieved matches led to the overall similarity score, viability/novelty rating, verdict, and the 10 ranked uniqueness recommendations.

---

### User Story 4 - Experience Interactive Animated AI Character Progress & Recover From Source Failures (Priority: P4)

Because multi-source retrieval and three-stage evaluation take noticeable time, the user sees an interactive animated AI character progress stage during execution rather than a static spinner. While Stage 1 (the 5-agent parallel Retrieval Swarm) runs, a lively animated AI scout character inspects code repositories, research papers, Google Scholar publications, patents, and market news in real time, reflecting live agent completions. When Stage 2 begins, the stage transitions cleanly to animated Proponent, Opponent, and Judge characters deliberating in sequence. If an external data source fails or times out, the system notifies the user clearly about partial coverage rather than silently failing or crashing.

**Why this priority**: Engaging real-time visual storytelling keeps users informed during multi-agent execution, makes the two-stage architecture intuitive, and gracefully handles third-party rate limits or network failures under real hackathon and demo conditions.

**Independent Test**: Trigger a validation run and observe the Stage 1 animated AI scout interacting with all 5 source nodes and transitioning to the Stage 2 Proponent -> Opponent -> Judge animated characters; also simulate one unreachable retrieval source and verify the dashboard flags the unavailable domain while completing evaluation with the remaining 4 sources.

**Acceptance Scenarios**:

1. **Given** a user submits an idea for validation, **When** Stage 1 parallel retrieval is underway, **Then** the dashboard displays an interactive animated AI scout character actively inspecting all five domains (GitHub, Academic, Google Scholar, Patent, and Market/News) with live per-source completion updates.
2. **Given** Stage 1 completes and Stage 2 begins, **When** the Adversarial Debate Engine executes sequentially, **Then** the animated stage transitions to the Proponent, Opponent, and Judge characters highlighting each active speaker as they deliberate.
3. **Given** a user interacts with the animated character stage (such as hovering or selecting an active scout node or debate character) or has reduced-motion preferences enabled, **When** they inspect the progress stage, **Then** it displays concise contextual status details and honors reduced-motion preferences without losing stage visibility.
4. **Given** one of the five retrieval agents encounters an upstream timeout or error, **When** the other retrieval agents succeed, **Then** the validation completes using the available evidence and visibly flags which source domain had partial or unavailable results.
5. **Given** a critical failure prevents completing the evaluation, **When** processing aborts, **Then** the user sees a clear, non-technical error message and can retry or edit their idea without retyping from scratch.

---

### Edge Cases

- What happens when a user submits a very broad one-word or ambiguous prompt (e.g., "AI")? The system validates minimum descriptive length/detail and prompts for a clearer problem statement before running retrieval.
- What happens when a user submits an idea containing special characters, formatting, or long multi-paragraph text? Input is sanitized and bounded cleanly up to the maximum supported character limit without truncating silently mid-thought without notice.
- What happens when all five retrieval agents return zero matches? The system treats absence of matches as low prior-art overlap, notes the empty search results transparently, and lets the debate agents evaluate intrinsic feasibility and potential blind spots rather than crashing.
- What happens when duplicate items appear across sources (e.g., a thesis appearing in both Google Scholar and Semantic Scholar, or a paper cited in a GitHub repository)? Each domain reports its own findings cleanly, and cross-source duplicates are deduplicated or accounted for by the Judge rather than artificially inflating similarity beyond 100%.
- What happens when the Judge generates recommendations that are highly similar or fewer than 10 distinct items? Output validation enforces 10 distinct ranked recommendations (ranks 1–10) ordered by differentiation impact.
- What happens when a user clicks "Show 7 More Recommendations" and then starts a new validation run? The new run resets the progressive-disclosure state so only the top 3 recommendations are expanded initially for the new report.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The web dashboard MUST allow users to enter a project idea or problem statement and submit it for validation, enforcing non-empty input with a minimum length of 20 characters and a maximum length of 5,000 characters.
- **FR-002**: Upon submission, the system MUST execute a Retrieval Swarm consisting of five specialized retrieval agents running concurrently in parallel:
  - **Code Agent**: Searches public GitHub repositories for matching implementations and existing open-source projects.
  - **Academic Agent**: Searches arXiv and Semantic Scholar for relevant research papers and preprints.
  - **Google Scholar Agent**: Searches student papers, university theses, dissertations, and scholarly publications.
  - **Patent Agent**: Searches prior-art patent records for overlapping inventions and claims.
  - **Market/News Agent**: Searches tech news, startup listings, and past hackathon winners for commercial and competitive precedents.
- **FR-003**: Each retrieval agent MUST produce structured match entries containing, at minimum: title, source category, summary/snippet, canonical URL or identifier, and an individual similarity score (0–100%).
- **FR-004**: After the parallel Retrieval Swarm completes (or reaches per-agent timeout), the system MUST execute an Adversarial Debate Engine strictly sequentially across three agents:
  1. **Proponent Agent**: Receives the user's idea and aggregated retrieval evidence, and outputs structured arguments for technical feasibility, strengths, and opportunity.
  2. **Opponent Agent**: Receives the user's idea, aggregated retrieval evidence, and the Proponent's output, and outputs structured counterarguments identifying flaws, market saturation, and duplicate projects.
  3. **Judge Agent**: Receives the user's idea, aggregated retrieval evidence, and both the Proponent and Opponent outputs, and produces the final structured evaluation.
- **FR-005**: The Judge Agent MUST output all of the following required deliverables in a strictly validated structure:
  - Overall similarity percentage (integer or numeric value bounded `0` to `100`).
  - Viability/novelty rating (numeric rating bounded `1` to `10`).
  - Ordered list of matched repositories, academic papers, Google Scholar publications/theses, patents, and market/news items sorted by individual similarity score descending.
  - A clear binary/explicit verdict stating whether the problem is **Already Solved** or **Unsolved** (with supporting justification).
  - Exactly **10 ranked actionable recommendations** (ranks 1–10 in priority order) explaining how to differentiate and make the idea unique.
- **FR-006**: The dashboard MUST display the overall similarity percentage, viability/novelty rating, Solved/Unsolved verdict, ranked prior-art evidence list, Proponent/Opponent/Judge debate breakdown, and the **top 3 actionable recommendations immediately**, accompanied by a **"Show 7 More Recommendations"** toggle button that reveals or hides recommendations ranked 4 through 10.
- **FR-007**: The system MUST handle individual retrieval agent failures or timeouts gracefully by capturing a source-level status (succeeded, empty, or failed/timed out) and surfacing partial-coverage warnings to the user rather than discarding valid results from healthy agents.
- **FR-008**: During validation execution, the dashboard MUST render an interactive animated AI character progress stage that:
  - Displays an animated AI scout character actively inspecting all five retrieval domains (GitHub, Academic, Google Scholar, Patent, and Market/News) in real time during Stage 1.
  - Transitions smoothly to animated Proponent, Opponent, and Judge debate characters sequentially during Stage 2 as each deliberation step runs.
  - Allows users to inspect active stage details on interaction and degrades gracefully when reduced-motion preferences are enabled.
- **FR-009**: All external credentials and service keys required by retrieval sources and reasoning providers MUST be supplied strictly through environment configuration and never embedded in client-accessible output or source code.

### Key Entities

- **Validation Request**: User-submitted problem statement or project idea text, submission timestamp, and optional execution metadata.
- **Retrieved Evidence Item**: A single prior-art match discovered by one of the five retrieval agents, carrying title, source domain (`GitHub`, `Academic`, `Google Scholar`, `Patent`, `Market/News`), canonical URL or identifier, relevance summary, and individual similarity score (0–100%).
- **Retrieval Swarm Result**: Aggregated collection of Retrieved Evidence Items across all five agents along with per-agent execution status (success, empty, or error/timeout) and retrieval metadata.
- **Debate Argument**: Structured position produced by a sequential debate agent (`Proponent` or `Opponent`), containing core thesis, supporting points, cited evidence references, and risk or opportunity highlights.
- **Actionable Recommendation**: A ranked differentiation step (rank `1`–`10`) containing title, concrete action, and expected uniqueness impact.
- **Validation Verdict**: Final structured output from the `Judge` agent containing overall similarity percentage (0–100%), viability/novelty rating (1–10), ordered list of matched prior-art items, explicit `Already Solved` / `Unsolved` verdict with rationale, and exactly 10 ranked actionable differentiation recommendations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can enter a problem statement and view a complete validation report (verdict, similarity score, viability/novelty rating, ranked matches, debate arguments, top 3 immediate recommendations, and toggleable 7 additional recommendations) in a single uninterrupted workflow.
- **SC-002**: 100% of completed validations return strictly valid, bounded outputs: similarity percentage within 0–100%, viability/novelty rating within 1–10, an explicit Solved or Unsolved verdict, and exactly 10 ranked uniqueness recommendations.
- **SC-003**: Parallel execution of the 5 retrieval agents completes in no more than the slowest single retrieval source plus orchestration overhead (avoiding sequential 5x latency accumulation), targeting end-to-end validation completion under 45 seconds under normal upstream conditions.
- **SC-004**: 100% of matched prior-art items displayed in the ranked list are ordered in non-increasing similarity order and include verifiable source attribution and reference identifiers or links across all five domains.
- **SC-005**: When 1 of the 5 retrieval sources fails or times out in testing, 100% of runs still produce a complete verdict with visible partial-coverage notice rather than failing the entire request.
- **SC-006**: 100% of validation runs display the two-stage animated character progress view (AI scout across 5 sources in Stage 1, transitioning to Proponent/Opponent/Judge characters in Stage 2) and keep the initial recommendations view capped at 3 items until the user activates "Show 7 More Recommendations".
- **SC-007**: Zero client-exposed secrets or malformed unvalidated agent outputs reach the dashboard UI.

## Assumptions

- **Target Audience & Access**: SynthetixAI is initially accessible as a public/open web dashboard for hackathon participants, students, founders, and researchers without requiring user account registration or login for v1.
- **Session Persistence**: Validation reports are generated on demand and displayed within the active user session; persistent user accounts, saved project libraries, and collaborative sharing links are out of scope for the initial version unless added in a future feature.
- **Public Data Sources**: Retrieval agents search publicly accessible repositories, academic indexes (arXiv, Semantic Scholar), scholarly publication/thesis indexes (Google Scholar), public patent indexes, and public web/news/hackathon sources subject to upstream source rate limits.
- **Language**: Initial problem statements, evidence summaries, debate arguments, and recommendations operate in English.
- **Verdict Semantics**: The Judge outputs a clear `Already Solved` or `Unsolved` determination; borderline or partially addressed problems are classified under whichever determination best reflects whether existing solutions already satisfy the core problem statement, with nuance explained in the rationale and reflected in the similarity percentage and viability/novelty score.

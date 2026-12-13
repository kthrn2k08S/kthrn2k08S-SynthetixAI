<!--
Sync Impact Report
- Version change: 1.0.0 -> 1.1.0
- Modified principles:
  - III. Hybrid Agent Execution Model (expanded Retrieval Stage from 4 to 5 async parallel agents: GitHub, Academic, Google Scholar, Patent, Market/News)
  - V. Contract & Execution Verification (updated automated parallel-dispatch verification count from 4 to 5 retrieval agents)
- Modified sections:
  - Architecture & Deployment Constraints (Agent Topology updated to 5 parallel retrieval agents + 3 sequential debate agents)
- Added sections: None
- Removed sections: None
- Follow-up TODOs: None
-->
# SynthetixAI Constitution

## Core Principles

### I. Decoupled Stack & Deployment Architecture

SynthetixAI MUST maintain a clear separation between its presentation tier and its orchestration/API tier. The frontend MUST be built with Next.js (App Router) and styled with Tailwind CSS, designed for deployment on Vercel. The backend MUST be built with Python FastAPI, designed for deployment on Render, with all source code hosted and versioned on GitHub.

**Rationale**: Decoupling the Next.js UI from the Python FastAPI multi-agent runtime enables independent scaling, clean HTTP/JSON boundaries, and zero-friction deployment across Vercel and Render.

### II. Strict Pydantic Schema Contracts (NON-NEGOTIABLE)

Every multi-agent input, intermediate state, and output MUST be defined and validated using strict Pydantic models. Raw, untyped dictionaries or unvalidated LLM text blobs MUST NOT pass between agents or cross API boundaries without explicit schema validation.

**Rationale**: Strict Pydantic schemas enforce deterministic structure over probabilistic model outputs, catch malformed agent responses early, and provide self-documenting FastAPI OpenAPI contracts for the Next.js frontend.

### III. Hybrid Agent Execution Model

The multi-agent pipeline MUST enforce distinct concurrency semantics per stage:

- **Retrieval Stage (Parallel Async)**: The 5 retrieval agents (GitHub, Academic, Google Scholar, Patent, and Market/News) MUST execute concurrently using asynchronous Python I/O (`asyncio`).
- **Adversarial Debate Stage (Sequential)**: The 3 adversarial debate agents (Proponent, Opponent, and Judge) MUST execute strictly sequentially in order (`Proponent` -> `Opponent` -> `Judge`), where each agent consumes the validated Pydantic output of the preceding step(s).

**Rationale**: Parallelizing independent external retrievals across all 5 prior-art domains minimizes end-to-end latency, while sequential adversarial debate guarantees that Opponent directly rebuts Proponent's claims and Judge evaluates both complete arguments fairly.

### IV. Environment-Driven Secrets Management (NON-NEGOTIABLE)

API keys, provider tokens, database credentials, and any other secrets MUST NEVER be hardcoded in source files, tests, prompts, or committed configuration. All secrets MUST be loaded at runtime from environment variables (e.g., via platform environment settings on Vercel and Render, or git-ignored `.env` files during local development, documented only with placeholder names in `.env.example`).

**Rationale**: Preventing hardcoded secrets protects external API quotas and user/system security across public or shared GitHub repositories and cloud deployments.

### V. Contract & Execution Verification

Changes to agent schemas, orchestration order, or API endpoints MUST include automated verification covering Pydantic schema validation (including failure on malformed payloads), async parallel dispatch of all 5 retrieval agents, and sequential ordering of the 3 debate agents.

**Rationale**: Automated tests verify that core architectural invariants hold as prompts, LLM providers, and retrieval sources evolve.

## Architecture & Deployment Constraints

- **Frontend Stack**: Next.js (App Router) + Tailwind CSS; communicates with the FastAPI backend exclusively through documented API endpoints and environment-configured base URLs.
- **Backend Stack**: Python FastAPI + Pydantic (strict mode/typed schemas) + `asyncio` orchestration.
- **Source Control & Hosting**: GitHub repository with deployment targets configured for Vercel (Next.js frontend) and Render (FastAPI backend).
- **Agent Topology**:
  - Retrieval Agents (5, async parallel): `GitHub`, `Academic`, `Google Scholar`, `Patent`, `Market/News`.
  - Debate Agents (3, strict sequential): `Proponent` -> `Opponent` -> `Judge`.
- **Configuration Hygiene**: All sensitive environment variables MUST remain externalized; repository commits MUST be checked so no live keys or `.env` files are tracked.

## Development Workflow & Quality Gates

1. **Constitution Compliance**: Every specification (`/speckit-specify`), technical plan (`/speckit-plan`), task breakdown (`/speckit-tasks`), and pull request MUST verify compliance with Principles I–V.
2. **Schema-First Changes**: New agent capabilities or UI fields MUST begin by updating or adding the corresponding Pydantic schema before wiring frontend consumption or agent prompts.
3. **Pre-Merge Checks**: Code reviews MUST confirm no hardcoded secrets, no blocking synchronous calls in the retrieval fan-out path, and strict preservation of the `Proponent` -> `Opponent` -> `Judge` sequence.

## Governance

This constitution supersedes ad-hoc engineering practices for SynthetixAI. Any deviation from these principles MUST be explicitly documented and justified in the relevant plan or architecture record before implementation.

Amendments require:
- A documented rationale explaining the governance or architectural change.
- Explicit update to `.specify/memory/constitution.md` with an incremented semantic version:
  - **MAJOR**: Backward-incompatible removal or redefinition of core principles or execution/security guarantees.
  - **MINOR**: Addition of a new principle/section or material expansion of existing governance rules.
  - **PATCH**: Clarifications, wording improvements, or non-semantic fixes.
- Alignment check across dependent Spec Kit artifacts (`spec.md`, `plan.md`, `tasks.md`).

**Version**: 1.1.0 | **Ratified**: 2026-12-12 | **Last Amended**: 2026-12-12

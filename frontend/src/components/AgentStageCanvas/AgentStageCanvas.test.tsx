import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { SourceDomain } from "@/lib/api/types";
import type { ScoutAgentLiveState } from "./ScoutSvgStage";
import { AgentStageCanvas } from "./AgentStageCanvas";

const AGENTS: Record<SourceDomain, ScoutAgentLiveState> = {
  GITHUB: {
    domain: "GITHUB",
    status: "SUCCEEDED",
    queryUsed: "security pr bot",
    matchCount: 4,
    durationMs: 210,
    highlightTitle: "acme/pr-guard",
  },
  ACADEMIC: { domain: "ACADEMIC", status: "RUNNING", queryUsed: "security pr bot" },
  GOOGLE_SCHOLAR: {
    domain: "GOOGLE_SCHOLAR",
    status: "FAILED",
    queryUsed: "security pr bot",
    errorMessage: "GOOGLE_SCHOLAR source unavailable.",
  },
  PATENT: { domain: "PATENT", status: "PENDING" },
  MARKET_NEWS: { domain: "MARKET_NEWS", status: "EMPTY", matchCount: 0, durationMs: 180 },
};

describe("AgentStageCanvas", () => {
  it("renders Stage 1 5-scout view and transitions to Stage 2 debate characters", async () => {
    const user = userEvent.setup();
    const { rerender } = render(
      <AgentStageCanvas status="RETRIEVING" agents={AGENTS} proponent={null} opponent={null} />
    );

    expect(screen.getByText(/ai retrieval scout/i)).toBeInTheDocument();
    expect(screen.getByText(/top signal: acme\/pr-guard/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /google scholar/i }));
    expect(screen.getByText(/google_scholar source unavailable/i)).toBeInTheDocument();

    rerender(
      <AgentStageCanvas
        status="DEBATING_OPPONENT"
        agents={AGENTS}
        proponent={{
          role: "PROPONENT",
          thesis: "Proponent feasibility thesis.",
          supportingPoints: ["A", "B"],
          feasibilityHighlights: ["C"],
          citedEvidenceIds: [],
        }}
        opponent={null}
      />
    );

    expect(await screen.findByText(/adversarial debate trio/i)).toBeInTheDocument();
  });
});

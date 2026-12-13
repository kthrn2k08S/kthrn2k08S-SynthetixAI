import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type {
  DebateTurn,
  EvidenceId,
  OpponentArgument,
  ProponentArgument,
  ValidationVerdict,
} from "@/lib/api/types";
import { DebatePanel } from "./DebatePanel";

const PROPONENT: ProponentArgument = {
  role: "PROPONENT",
  thesis: "Strong developer demand and fast MVP delivery.",
  supportingPoints: ["Uses AST tooling", "Low infra cost"],
  feasibilityHighlights: ["Deployable in 1 weekend"],
  citedEvidenceIds: ["ev-1" as EvidenceId],
};

const OPPONENT: OpponentArgument = {
  role: "OPPONENT",
  thesis: "Crowded market with established GitHub apps.",
  flawsAndRisks: ["False positives", "Prompt injection"],
  saturationSignals: ["20+ competing repos"],
  duplicateProjects: ["acme/pr-guard"],
  rebuttalToProponent: "Weekend MVPs lack enterprise compliance differentiation.",
  citedEvidenceIds: ["ev-1" as EvidenceId],
};

const VERDICT: ValidationVerdict = {
  role: "JUDGE",
  overallSimilarityPercentage: 70,
  viabilityNoveltyRating: 6,
  verdict: "ALREADY_SOLVED",
  verdictRationale: "Existing tools address generic scanning.",
  matchedItems: [],
  recommendations: Array.from({ length: 10 }, (_, i) => ({
    rank: i + 1,
    title: `Rec ${i + 1}`,
    action: `Actionable differentiation step ${i + 1} for users.`,
    differentiationImpact: `Impact ${i + 1}.`,
  })),
  judgeSynthesis: "Opponent saturation evidence outweighs generic MVP speed.",
};

describe("DebatePanel", () => {
  it("switches cleanly between Proponent, Opponent, and Judge Synthesis tabs", async () => {
    const user = userEvent.setup();
    render(<DebatePanel proponent={PROPONENT} opponent={OPPONENT} verdict={VERDICT} />);

    expect(screen.getByText(PROPONENT.thesis)).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /2\. opponent/i }));
    expect(screen.getByText(OPPONENT.rebuttalToProponent)).toBeInTheDocument();
    expect(screen.getByText(/duplicate: acme\/pr-guard/i)).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /3\. judge synthesis/i }));
    expect(screen.getByText(VERDICT.judgeSynthesis)).toBeInTheDocument();
  });

  it("toggles into side-by-side comparison mode showing all 3 debate stages", async () => {
    const user = userEvent.setup();
    render(<DebatePanel proponent={PROPONENT} opponent={OPPONENT} verdict={VERDICT} />);

    await user.click(screen.getByRole("button", { name: /compare all/i }));
    expect(screen.getByText(PROPONENT.thesis)).toBeInTheDocument();
    expect(screen.getByText(OPPONENT.thesis)).toBeInTheDocument();
    expect(screen.getByText(VERDICT.judgeSynthesis)).toBeInTheDocument();
  });

  it("toggles the plain-English Simple Explain card and renders Export Report", async () => {
    const user = userEvent.setup();
    render(<DebatePanel proponent={PROPONENT} opponent={OPPONENT} verdict={VERDICT} />);

    const simpleBtn = screen.getByRole("button", { name: /simple explain/i });
    expect(simpleBtn).toHaveAttribute("aria-expanded", "false");

    await user.click(simpleBtn);
    expect(simpleBtn).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText(/10-second plain-english summary/i)).toBeInTheDocument();
    expect(screen.getByText(/#1 recommended pivot:/i)).toBeInTheDocument();
    expect(screen.getByText("Rec 1")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /export report/i })).toBeInTheDocument();
  });

  it("renders grouped 3-round courtroom transcript with reply attribution and verdict", () => {
    const rounds: DebateTurn[] = [
      {
        turnId: "r1-proponent",
        roundNumber: 1,
        roundKind: "OPENING",
        roundLabel: "Round 1: Openings",
        speaker: "PROPONENT",
        replyingTo: null,
        headline: "Opening defense on AST taint checks.",
        summary: "Uses lightweight static graphs.",
        points: ["Point A"],
        citedEvidenceIds: ["ev-1"],
      },
      {
        turnId: "r1-opponent",
        roundNumber: 1,
        roundKind: "OPENING",
        roundLabel: "Round 1: Openings",
        speaker: "OPPONENT",
        replyingTo: "PROPONENT",
        headline: "Cross-attack on PR bot fatigue.",
        summary: "Developers mute noisy CI bots.",
        points: ["Alert fatigue"],
        citedEvidenceIds: [],
      },
      {
        turnId: "r1-judge",
        roundNumber: 1,
        roundKind: "INTERVENTION",
        roundLabel: "Bench Intervention (Judge)",
        speaker: "JUDGE",
        replyingTo: "BOTH",
        headline: "What prevents false positives in monorepos?",
        summary: "Explain your noise threshold vs incumbents.",
        points: ["How do you cut false positives under 5%?"],
        citedEvidenceIds: [],
      },
      {
        turnId: "r2-proponent",
        roundNumber: 2,
        roundKind: "REBUTTAL",
        roundLabel: "Round 2: Rebuttals",
        speaker: "PROPONENT",
        replyingTo: "JUDGE",
        headline: "Sandbox execution prunes dead paths before commenting.",
        summary: "Only verified PoCs trigger inline PR warnings.",
        points: ["PoC gating"],
        citedEvidenceIds: ["ev-1"],
      },
      {
        turnId: "r3-opponent",
        roundNumber: 3,
        roundKind: "CLOSING",
        roundLabel: "Round 3: Closings",
        speaker: "OPPONENT",
        replyingTo: "PROPONENT",
        headline: "Closing risk on CI latency budgets.",
        summary: "Sandbox replay adds runner cost.",
        points: ["Latency overhead"],
        citedEvidenceIds: [],
      },
    ];

    render(
      <DebatePanel
        proponent={PROPONENT}
        opponent={OPPONENT}
        verdict={VERDICT}
        rounds={rounds}
      />
    );

    expect(screen.getByText("Round 1: Opening Statements")).toBeInTheDocument();
    expect(screen.getByText("Bench Intervention")).toBeInTheDocument();
    expect(screen.getByText("Round 2: Rebuttals")).toBeInTheDocument();
    expect(screen.getByText("Round 3: Closings")).toBeInTheDocument();
    expect(screen.getByText("Final Verdict")).toBeInTheDocument();
    expect(screen.getAllByText("Replying to Proponent")).toHaveLength(2);
    expect(screen.getByText("Replying to Judge")).toBeInTheDocument();
    expect(screen.getByText("Sandbox execution prunes dead paths before commenting.")).toBeInTheDocument();

    const chatContainer = screen.getByTestId("courtroom-chat");
    expect(chatContainer.className).toContain("overflow-y-auto");
    expect(chatContainer.className).toContain("max-h-[560px]");

    const proponentMsg = chatContainer.querySelector('[data-speaker="PROPONENT"]');
    const opponentMsg = chatContainer.querySelector('[data-speaker="OPPONENT"]');
    const judgeMsg = chatContainer.querySelector('[data-speaker="JUDGE"]');
    expect(proponentMsg?.className).toContain("justify-end");
    expect(opponentMsg?.className).toContain("justify-start");
    expect(judgeMsg?.className).toContain("justify-center");
    expect(screen.getByText(/“Opening defense on AST taint checks\.”/)).toBeInTheDocument();
  });
});

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { EvidenceId, ValidationVerdict } from "@/lib/api/types";
import { VerdictSummaryPanel } from "./VerdictSummaryPanel";

const SAMPLE_VERDICT: ValidationVerdict = {
  role: "JUDGE",
  overallSimilarityPercentage: 68,
  viabilityNoveltyRating: 7,
  verdict: "UNSOLVED",
  verdictRationale: "No existing tool unifies cross-file taint proofs with zero-config PR diffs.",
  matchedItems: [
    {
      evidenceId: "ev-1" as EvidenceId,
      title: "Sample Repo",
      sourceDomain: "GITHUB",
      canonicalUrl: "https://github.com/org/repo",
      canonicalIdentifier: "org/repo",
      summary: "Static linter.",
      similarityScore: 68,
      overlapReason: "Shares PR comment integration.",
    },
  ],
  recommendations: Array.from({ length: 10 }, (_, i) => ({
    rank: i + 1,
    title: `Recommendation ${i + 1}`,
    action: `Implement focused differentiation step ${i + 1} for builders.`,
    differentiationImpact: `Improves novelty ${i + 1}.`,
  })),
  judgeSynthesis: "Proponent strengths outweigh saturation with targeted differentiation.",
};

describe("VerdictSummaryPanel", () => {
  it("renders verdict classification with percentage badge, progressbar, and 1-10 rating", () => {
    render(<VerdictSummaryPanel verdict={SAMPLE_VERDICT} />);

    expect(screen.getByText(/unsolved opportunity · 68% match/i)).toBeInTheDocument();
    expect(screen.getByText("68%")).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "68");
    expect(screen.getByText("7")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /export report/i })).toBeInTheDocument();
  });

  it("renders Already Solved and Saturated percentage badges cleanly", () => {
    const { rerender } = render(
      <VerdictSummaryPanel
        verdict={{
          ...SAMPLE_VERDICT,
          verdict: "ALREADY_SOLVED",
          overallSimilarityPercentage: 72,
          viabilityNoveltyRating: 5,
        }}
      />
    );
    expect(screen.getByText(/already solved · 72% match/i)).toBeInTheDocument();

    rerender(
      <VerdictSummaryPanel
        verdict={{
          ...SAMPLE_VERDICT,
          verdict: "ALREADY_SOLVED",
          overallSimilarityPercentage: 88,
          viabilityNoveltyRating: 2,
        }}
      />
    );
    expect(screen.getByText(/already solved · saturated · 88% match/i)).toBeInTheDocument();
  });
});

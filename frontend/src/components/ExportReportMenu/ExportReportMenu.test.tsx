import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { EvidenceId, ValidationVerdict } from "@/lib/api/types";
import { buildValidationReportMarkdown } from "@/lib/export/markdownReport";
import { ExportReportMenu } from "./ExportReportMenu";

const VERDICT: ValidationVerdict = {
  role: "JUDGE",
  overallSimilarityPercentage: 34,
  viabilityNoveltyRating: 8,
  verdict: "UNSOLVED",
  verdictRationale: "Meaningful domain workflow gap remains unresolved.",
  matchedItems: [
    {
      evidenceId: "ev-1" as EvidenceId,
      title: "Prior Art Paper",
      sourceDomain: "ACADEMIC",
      canonicalUrl: "https://arxiv.org/abs/2501.00001",
      canonicalIdentifier: "arXiv:2501.00001",
      summary: "Research abstract.",
      similarityScore: 34,
      overlapReason: "Adjacent evaluation loop.",
    },
    {
      evidenceId: "ev-bad" as EvidenceId,
      title: "Unsafe Scheme Item",
      sourceDomain: "MARKET_NEWS",
      canonicalUrl: "javascript:alert(1)",
      canonicalIdentifier: "Bad-1",
      summary: "Ignored URL.",
      similarityScore: 10,
      overlapReason: "Keyword only.",
    },
  ],
  recommendations: Array.from({ length: 10 }, (_, i) => ({
    rank: i + 1,
    title: `Pivot ${i + 1}`,
    action: `Execute wedge action ${i + 1} for early adopters.`,
    differentiationImpact: `Impact ${i + 1}.`,
  })),
  judgeSynthesis: "Proceed with clinical workflow wedge.",
};

describe("ExportReportMenu & Markdown generation", () => {
  it("generates complete structured Markdown with safe links, transcript, and all 10 pivots", () => {
    const md = buildValidationReportMarkdown({
      validationId: "val_exp_1",
      problemStatement: "Offline triage copilot for rural emergency clinics.",
      focusArea: "Healthcare",
      rounds: [
        {
          turnId: "r1-judge",
          roundNumber: 1,
          roundKind: "INTERVENTION",
          roundLabel: "Bench Intervention (Judge)",
          speaker: "JUDGE",
          replyingTo: "BOTH",
          headline: "Prove offline reliability without cellular sync.",
          summary: "Bench question targeting offline edge sync.",
          points: ["How are clinic conflicts merged?"],
          citedEvidenceIds: [],
        },
      ],
      verdict: VERDICT,
    });

    expect(md).toContain("# SynthetixAI Validation Report");
    expect(md).toContain("## Courtroom Debate Transcript");
    expect(md).toContain("Bench Intervention (Judge) · JUDGE (Replying to BOTH)");
    expect(md).toContain("Prove offline reliability without cellular sync.");
    expect(md).toContain("**Track / Focus Area:** Healthcare");
    expect(md).toContain("**Overall Similarity:** 34%");
    expect(md).toContain("10. **Pivot 10**");
    expect(md).toContain("[Prior Art Paper](https://arxiv.org/abs/2501.00001)");
    expect(md).not.toContain("javascript:alert(1)");
  });

  it("copies AI-ready brief and triggers Markdown download", async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });

    const createObjectURL = vi.fn(() => "blob:mock-report");
    const revokeObjectURL = vi.fn();
    URL.createObjectURL = createObjectURL;
    URL.revokeObjectURL = revokeObjectURL;

    render(
      <ExportReportMenu
        source={{
          validationId: "val_exp_1",
          problemStatement: "Offline triage copilot.",
          verdict: VERDICT,
        }}
      />
    );

    await user.click(screen.getByRole("button", { name: /export report/i }));
    await user.click(screen.getByRole("menuitem", { name: /copy for ai/i }));
    expect(writeText).toHaveBeenCalledTimes(1);
    expect(writeText.mock.calls[0][0]).toContain("SynthetixAI Validation Report");

    await user.click(screen.getByRole("menuitem", { name: /download \.md/i }));
    expect(createObjectURL).toHaveBeenCalledTimes(1);
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:mock-report");
  });
});

import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { EvidenceId, ValidationId, ValidationReport } from "@/lib/api/types";
import {
  loadValidationHistory,
  removeValidationHistoryItem,
  type SavedValidationRun,
  upsertValidationHistory,
} from "@/lib/history/validationHistory";
import { HistorySidebar } from "./HistorySidebar";

const SAMPLE_REPORT: ValidationReport = {
  validationId: "val_hist_1" as ValidationId,
  problemStatement: "An AI cold-chain telemetry verifier for rural vaccine clinics.",
  status: "COMPLETED",
  createdAt: "2026-12-13T10:00:00Z",
  completedAt: "2026-12-13T10:00:12Z",
  verdict: {
    role: "JUDGE",
    overallSimilarityPercentage: 25,
    viabilityNoveltyRating: 8,
    verdict: "UNSOLVED",
    verdictRationale: "Strong multi-constraint gap remains in offline telemetry.",
    matchedItems: [
      {
        evidenceId: "ev-1" as EvidenceId,
        title: "ColdChain Repo",
        sourceDomain: "GITHUB",
        canonicalUrl: "https://github.com/org/coldchain",
        canonicalIdentifier: "org/coldchain",
        summary: "Temperature tracker.",
        similarityScore: 25,
        overlapReason: "Tracks storage temperature.",
      },
    ],
    recommendations: Array.from({ length: 10 }, (_, i) => ({
      rank: i + 1,
      title: `Move ${i + 1}`,
      action: `Ship differentiator ${i + 1} with offline verification.`,
      differentiationImpact: `Impact ${i + 1}.`,
    })),
    judgeSynthesis: "Novel wedge verified.",
  },
};

describe("HistorySidebar & localStorage persistence", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it("persists, restores, and deletes validation history runs", async () => {
    const saved = upsertValidationHistory([], SAMPLE_REPORT, "HealthTech");
    expect(loadValidationHistory()).toHaveLength(1);

    const user = userEvent.setup();
    const onSelect = vi.fn<(item: SavedValidationRun) => void>();
    const onDelete = vi.fn<(id: string) => void>();
    const onNew = vi.fn();

    render(
      <HistorySidebar
        history={saved}
        activeValidationId={null}
        desktopCollapsed={false}
        mobileOpen={false}
        onToggleDesktopCollapse={vi.fn()}
        onCloseMobile={vi.fn()}
        onNewValidation={onNew}
        onSelectHistory={onSelect}
        onDeleteHistory={onDelete}
      />
    );

    expect(screen.getByText("Unsolved · 25%")).toBeInTheDocument();
    expect(screen.getByText("HealthTech")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /new validation/i }));
    expect(onNew).toHaveBeenCalledTimes(1);

    await user.click(
      screen.getByRole("button", { name: /^an ai cold-chain telemetry verifier/i })
    );
    expect(onSelect).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole("button", { name: /delete saved validation/i }));
    expect(onDelete).toHaveBeenCalledWith("val_hist_1");

    const remaining = removeValidationHistoryItem(saved, "val_hist_1");
    expect(remaining).toHaveLength(0);
    expect(loadValidationHistory()).toHaveLength(0);
  });
});

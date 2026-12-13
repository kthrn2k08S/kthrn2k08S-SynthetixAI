import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { ActionableRecommendation } from "@/lib/api/types";
import { RecommendationsPanel } from "./RecommendationsPanel";

const TEN_RECS: ActionableRecommendation[] = Array.from({ length: 10 }, (_, idx) => ({
  rank: idx + 1,
  title: `Pivot Title ${idx + 1}`,
  action: `Concrete differentiation action ${idx + 1} tailored to the idea.`,
  differentiationImpact: `Unique advantage ${idx + 1}.`,
}));

describe("RecommendationsPanel", () => {
  it("shows top 3 initially, toggles 7 more, and resets when validationId changes", async () => {
    const user = userEvent.setup();
    const { rerender } = render(
      <RecommendationsPanel validationId="val_1" recommendations={TEN_RECS} />
    );

    expect(screen.getByText("Pivot Title 1")).toBeInTheDocument();
    expect(screen.getByText("Pivot Title 3")).toBeInTheDocument();
    expect(screen.queryByText("Pivot Title 4")).not.toBeInTheDocument();

    const toggleBtn = screen.getByRole("button", { name: /show 7 more recommendations/i });
    expect(toggleBtn).toHaveAttribute("aria-expanded", "false");

    await user.click(toggleBtn);
    expect(screen.getByText("Pivot Title 4")).toBeInTheDocument();
    expect(screen.getByText("Pivot Title 10")).toBeInTheDocument();
    const collapseBtn = screen.getByRole("button", { name: /show fewer recommendations/i });
    expect(collapseBtn).toHaveAttribute("aria-expanded", "true");

    await user.click(collapseBtn);
    await waitFor(() => {
      expect(screen.queryByText("Pivot Title 4")).not.toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /show 7 more recommendations/i }));
    expect(screen.getByText("Pivot Title 4")).toBeInTheDocument();

    rerender(<RecommendationsPanel validationId="val_2" recommendations={TEN_RECS} />);
    expect(screen.queryByText("Pivot Title 4")).not.toBeInTheDocument();
  });
});

import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { PipelineStatusBar } from "./PipelineStatusBar";
import { TopHeader } from "../TopHeader/TopHeader";

describe("PipelineStatusBar", () => {
  it("renders a compact expandable unavailable-source chip next to 5 / 5 Scouts Done", async () => {
    const user = userEvent.setup();
    render(
      <PipelineStatusBar
        status="COMPLETED"
        completedAgents={5}
        failedDomains={["PATENT"]}
      />
    );

    expect(screen.getByText("5 / 5 Scouts Done")).toBeInTheDocument();
    const chip = screen.getByRole("button", { name: /patent unavailable/i });
    expect(chip).toHaveAttribute("aria-expanded", "false");

    await user.click(chip);
    expect(chip).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText(/partial source coverage/i)).toBeInTheDocument();
  });
});

describe("TopHeader", () => {
  it("toggles light/dark theme attribute and invokes New Validation callback", async () => {
    const user = userEvent.setup();
    const onNewValidation = vi.fn();
    render(<TopHeader showNewValidation={true} onNewValidation={onNewValidation} />);

    await user.click(screen.getByRole("button", { name: /new validation/i }));
    expect(onNewValidation).toHaveBeenCalledTimes(1);

    const themeBtn = screen.getByRole("button", { name: /switch to dark mode/i });
    await user.click(themeBtn);
    expect(document.documentElement.dataset.theme).toBe("dark");
  });
});

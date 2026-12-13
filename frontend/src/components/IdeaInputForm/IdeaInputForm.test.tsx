import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { IdeaInputForm } from "./IdeaInputForm";

describe("IdeaInputForm", () => {
  it("blocks short input with inline validation and submits valid 20+ char text", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    let value = "short";
    const onChange = vi.fn((next: string) => {
      value = next;
    });

    const { rerender } = render(
      <IdeaInputForm
        problemStatement={value}
        focusArea=""
        isSubmitting={false}
        onProblemChange={onChange}
        onFocusAreaChange={vi.fn()}
        onSubmit={onSubmit}
      />
    );

    await user.click(screen.getByRole("button", { name: /validate idea/i }));
    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(/at least 20 non-whitespace/i);

    rerender(
      <IdeaInputForm
        problemStatement="An AI pull request reviewer that detects security bugs with verifiable diffs."
        focusArea="DevTools"
        isSubmitting={false}
        onProblemChange={onChange}
        onFocusAreaChange={vi.fn()}
        onSubmit={onSubmit}
      />
    );
    await user.click(screen.getByRole("button", { name: /validate idea/i }));
    expect(onSubmit).toHaveBeenCalledTimes(1);
  });
});

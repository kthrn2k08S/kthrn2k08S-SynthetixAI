"use client";

import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";

const MIN_CHARS = 20;
const MAX_CHARS = 5000;

interface IdeaInputFormProps {
  problemStatement: string;
  focusArea: string;
  isSubmitting: boolean;
  onProblemChange: (value: string) => void;
  onFocusAreaChange: (value: string) => void;
  onSubmit: () => void;
}

export function IdeaInputForm({
  problemStatement,
  focusArea,
  isSubmitting,
  onProblemChange,
  onFocusAreaChange,
  onSubmit,
}: IdeaInputFormProps) {
  const [touched, setTouched] = useState(false);
  const trimmedLength = problemStatement.trim().length;
  const isTooShort = trimmedLength < MIN_CHARS;
  const isTooLong = trimmedLength > MAX_CHARS;
  const showValidationError = touched && (isTooShort || isTooLong);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setTouched(true);
    if (isTooShort || isTooLong || isSubmitting) return;
    onSubmit();
  };

  return (
    <Card>
      <CardHeader>
        <div>
          <h2 className="text-sm font-semibold text-[var(--text-primary)] sm:text-base">
            Problem Statement or Project Proposal
          </h2>
          <p className="text-xs text-[var(--text-secondary)]">
            Runs 5 parallel retrieval scouts followed by a 3-round Proponent, Opponent, and Judge courtroom review.
          </p>
        </div>
      </CardHeader>

      <CardBody>
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div>
            <label
              htmlFor="problem-statement"
              className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]"
            >
              Describe the problem and your proposed solution
            </label>
            <textarea
              id="problem-statement"
              rows={4}
              value={problemStatement}
              disabled={isSubmitting}
              onChange={(e) => onProblemChange(e.target.value)}
              onBlur={() => setTouched(true)}
              maxLength={MAX_CHARS + 50}
              placeholder="Describe the target problem, constraints, architecture, and who benefits..."
              aria-describedby="problem-statement-meta"
              aria-invalid={showValidationError}
              className="w-full rounded-md border border-[var(--border-default)] bg-[var(--bg-canvas)] px-3.5 py-2.5 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent-primary)] focus:outline-none disabled:bg-[var(--bg-subtle)]"
            />
            <div
              id="problem-statement-meta"
              className="mt-1.5 flex min-h-[1.25rem] items-center justify-between gap-3 text-xs"
            >
              <span
                role={showValidationError ? "alert" : undefined}
                className={
                  showValidationError
                    ? "font-medium text-[var(--status-error-text)]"
                    : "text-[var(--text-secondary)]"
                }
              >
                {showValidationError
                  ? isTooShort
                    ? `Enter at least ${MIN_CHARS} non-whitespace characters (${MIN_CHARS - trimmedLength} more needed).`
                    : `Keep your description within ${MAX_CHARS} characters.`
                  : `Minimum ${MIN_CHARS} characters for multi-agent prior-art retrieval.`}
              </span>
              <span className="font-mono tabular-nums shrink-0 text-[var(--text-muted)]">
                {trimmedLength} / {MAX_CHARS}
              </span>
            </div>
          </div>

          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div className="sm:max-w-xs sm:flex-1">
              <label
                htmlFor="focus-area"
                className="mb-1 block text-xs font-medium text-[var(--text-secondary)]"
              >
                Optional Track / Domain Focus
              </label>
              <input
                id="focus-area"
                type="text"
                maxLength={120}
                disabled={isSubmitting}
                value={focusArea}
                onChange={(e) => onFocusAreaChange(e.target.value)}
                placeholder="e.g., FinTech, Healthcare, DevTools"
                className="w-full rounded-md border border-[var(--border-default)] bg-[var(--bg-canvas)] px-3 py-2 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent-primary)] focus:outline-none disabled:bg-[var(--bg-subtle)]"
              />
            </div>

            <Button type="submit" disabled={isSubmitting} className="sm:min-w-[164px]">
              {isSubmitting ? "Running Swarm..." : "Validate Idea"}
            </Button>
          </div>
        </form>
      </CardBody>
    </Card>
  );
}

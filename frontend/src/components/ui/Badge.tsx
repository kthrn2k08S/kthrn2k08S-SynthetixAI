import type { ReactNode } from "react";

type BadgeTone = "neutral" | "accent" | "solved" | "unsolved" | "saturated" | "error";

const TONE_CLASSES: Record<BadgeTone, string> = {
  neutral:
    "bg-[var(--bg-subtle)] text-[var(--text-secondary)] border-[var(--border-default)]",
  accent:
    "bg-[var(--accent-soft-bg)] text-[var(--accent-primary)] border-[var(--accent-soft-border)]",
  solved:
    "bg-[var(--status-solved-bg)] text-[var(--status-solved-text)] border-[var(--status-solved-border)]",
  unsolved:
    "bg-[var(--status-unsolved-bg)] text-[var(--status-unsolved-text)] border-[var(--status-unsolved-border)]",
  saturated:
    "bg-[var(--status-saturated-bg)] text-[var(--status-saturated-text)] border-[var(--status-saturated-border)]",
  error:
    "bg-[var(--status-error-bg)] text-[var(--status-error-text)] border-[var(--status-error-border)]",
};

export function Badge({
  children,
  tone = "neutral",
  className = "",
}: {
  children: ReactNode;
  tone?: BadgeTone;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border px-2 py-0.5 text-xs font-medium ${TONE_CLASSES[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

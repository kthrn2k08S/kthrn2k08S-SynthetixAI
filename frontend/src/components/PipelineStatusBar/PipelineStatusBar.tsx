"use client";

import { useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import type { ScoutAgentLiveState } from "@/components/AgentStageCanvas/ScoutSvgStage";
import { Badge } from "@/components/ui/Badge";
import {
  AlertGeometricIcon,
  ChevronGeometricIcon,
  StatusDotIcon,
} from "@/components/ui/Icons";
import type { SourceDomain, ValidationRunStatus } from "@/lib/api/types";

const STATUS_LABELS: Record<ValidationRunStatus, string> = {
  QUEUED: "Queued validation run",
  RETRIEVING: "Stage 1: Running 5 retrieval agents in parallel",
  DEBATING_PROPONENT: "Stage 2: Proponent arguing feasibility",
  DEBATING_OPPONENT: "Stage 2: Opponent cross-examining flaws & prior art",
  DEBATING_JUDGE: "Stage 2: Judge weighing transcript & issuing verdict",
  COMPLETED: "Validation complete across retrieval and courtroom debate",
  FAILED: "Validation failed",
};

interface PipelineStatusBarProps {
  status: ValidationRunStatus;
  completedAgents: number;
  failedDomains?: SourceDomain[];
  agents?: Record<SourceDomain, ScoutAgentLiveState>;
}

export function PipelineStatusBar({
  status,
  completedAgents,
  failedDomains = [],
  agents,
}: PipelineStatusBarProps) {
  const [detailsOpen, setDetailsOpen] = useState(false);
  const reduceMotion = useReducedMotion();
  const isDone = status === "COMPLETED";
  const isError = status === "FAILED";

  const derivedFailed =
    failedDomains.length > 0
      ? failedDomains
      : agents
        ? (Object.values(agents)
            .filter((a) => a.status === "FAILED" || a.status === "TIMED_OUT")
            .map((a) => a.domain) as SourceDomain[])
        : [];

  const hasUnavailable = derivedFailed.length > 0;
  const chipLabel =
    derivedFailed.length === 1
      ? `${derivedFailed[0]} Unavailable`
      : `${derivedFailed.length} Sources Unavailable`;

  return (
    <div
      role="status"
      aria-live="polite"
      className="rounded-md border border-[var(--border-default)] bg-[var(--bg-surface)] px-4 py-2.5 text-xs"
    >
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex items-center gap-2 font-medium text-[var(--text-primary)]">
          <StatusDotIcon
            filled={isDone}
            className={`h-3.5 w-3.5 shrink-0 ${
              isDone
                ? "text-[var(--status-unsolved-accent)]"
                : isError
                  ? "text-[var(--status-error-text)]"
                  : "text-[var(--accent-primary)]"
            }`}
          />
          <span>{STATUS_LABELS[status]}</span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {hasUnavailable && (
            <button
              type="button"
              aria-expanded={detailsOpen}
              onClick={() => setDetailsOpen((prev) => !prev)}
              className="tactile-btn inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border border-[var(--status-solved-border)] bg-[var(--status-solved-bg)] px-2 py-0.5 text-xs font-medium text-[var(--status-solved-text)] hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent-primary)]"
            >
              <AlertGeometricIcon className="h-3 w-3 shrink-0" />
              <span>{chipLabel}</span>
              <ChevronGeometricIcon
                className={`h-3 w-3 shrink-0 transition-transform duration-150 ${
                  detailsOpen ? "rotate-180" : ""
                }`}
              />
            </button>
          )}

          <motion.div
            key={completedAgents}
            initial={
              reduceMotion ? { opacity: 0.85 } : { opacity: 0.85, transform: "scale(0.96)" }
            }
            animate={{ opacity: 1, transform: "scale(1)" }}
            transition={{ duration: 0.16, ease: [0.23, 1, 0.32, 1] }}
          >
            <Badge
              tone={isError ? "error" : isDone ? "unsolved" : "accent"}
              className="font-mono"
            >
              {completedAgents} / 5 Scouts Done
            </Badge>
          </motion.div>
        </div>
      </div>

      <AnimatePresence initial={false}>
        {hasUnavailable && detailsOpen && (
          <motion.div
            initial={
              reduceMotion
                ? { opacity: 0 }
                : { opacity: 0, transform: "translateY(-4px)" }
            }
            animate={{ opacity: 1, transform: "translateY(0px)" }}
            exit={
              reduceMotion
                ? { opacity: 0 }
                : { opacity: 0, transform: "translateY(-4px)" }
            }
            transition={{ duration: 0.16, ease: [0.23, 1, 0.32, 1] }}
            className="mt-2.5 rounded-sm border border-[var(--status-solved-border)] bg-[var(--status-solved-bg)] px-3 py-2 text-xs text-[var(--status-solved-text)]"
          >
            <p className="font-medium">
              Partial source coverage: upstream lookup was unavailable for{" "}
              <span className="font-mono font-semibold">{derivedFailed.join(", ")}</span>.
            </p>
            {agents && (
              <ul className="mt-1 space-y-0.5 text-[11px] opacity-90">
                {derivedFailed.map((domain) => (
                  <li key={domain}>
                    <span className="font-mono font-semibold">{domain}</span>:{" "}
                    {agents[domain]?.errorMessage ||
                      "Timed out or upstream error; continuing with remaining sources."}
                  </li>
                ))}
              </ul>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

"use client";

import { useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { AlertGeometricIcon, StatusDotIcon } from "@/components/ui/Icons";
import type { AgentExecutionStatus, SourceDomain } from "@/lib/api/types";

export interface ScoutAgentLiveState {
  domain: SourceDomain;
  status: AgentExecutionStatus;
  queryUsed?: string;
  matchCount?: number;
  durationMs?: number;
  highlightTitle?: string | null;
  errorMessage?: string | null;
}

const DOMAIN_META: Record<SourceDomain, { label: string; subtitle: string; code: string }> = {
  GITHUB: { label: "Code Agent", subtitle: "GitHub Repositories", code: "GH" },
  ACADEMIC: { label: "Academic Agent", subtitle: "arXiv & Semantic Scholar", code: "AC" },
  GOOGLE_SCHOLAR: { label: "Google Scholar", subtitle: "Student Papers & Theses", code: "GS" },
  PATENT: { label: "Patent Agent", subtitle: "Prior-Art Patents", code: "PT" },
  MARKET_NEWS: { label: "Market / News", subtitle: "Startups & Hackathons", code: "MK" },
};

export function ScoutSvgStage({
  agents,
}: {
  agents: Record<SourceDomain, ScoutAgentLiveState>;
}) {
  const [selectedDomain, setSelectedDomain] = useState<SourceDomain>("GITHUB");
  const reduceMotion = useReducedMotion();
  const domainOrder: SourceDomain[] = [
    "GITHUB",
    "ACADEMIC",
    "GOOGLE_SCHOLAR",
    "PATENT",
    "MARKET_NEWS",
  ];
  const selected = agents[selectedDomain];

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <motion.div
          aria-hidden="true"
          animate={
            reduceMotion
              ? undefined
              : { transform: ["translateY(0px)", "translateY(-2px)", "translateY(0px)"] }
          }
          transition={{ duration: 2.4, repeat: Infinity, ease: "easeInOut" }}
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-sm border border-[var(--accent-soft-border)] bg-[var(--accent-soft-bg)] text-[var(--accent-primary)]"
        >
          <svg viewBox="0 0 32 32" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={1.15}>
            <rect x="6" y="7" width="20" height="15" rx="2" fill="var(--bg-surface)" />
            <circle cx="12.5" cy="14" r="1.5" fill="var(--text-primary)" stroke="none" />
            <circle cx="19.5" cy="14" r="1.5" fill="var(--text-primary)" stroke="none" />
            <path d="M12.5 18.5H19.5" strokeLinecap="round" />
            <path d="M16 4V7" strokeLinecap="round" />
            <circle cx="25" cy="24" r="3" fill="var(--accent-soft-bg)" />
            <path d="M27.2 26.2L29.5 28.5" strokeLinecap="round" />
          </svg>
        </motion.div>
        <div>
          <p className="text-sm font-semibold text-[var(--text-primary)]">
            AI Retrieval Scout: Parallel Sweep
          </p>
          <p className="text-xs text-[var(--text-secondary)]">
            Inspecting 5 prior-art domains concurrently. Select any scout row for live telemetry.
          </p>
        </div>
      </div>

      <div className="divide-y divide-[var(--border-default)] rounded-md border border-[var(--border-default)] bg-[var(--bg-canvas)]">
        {domainOrder.map((domain) => {
          const item = agents[domain];
          const isSelected = selectedDomain === domain;
          const isRunning = item.status === "RUNNING" || item.status === "PENDING";
          const isError = item.status === "FAILED" || item.status === "TIMED_OUT";
          const isDone = item.status === "SUCCEEDED" || item.status === "EMPTY";

          return (
            <button
              key={domain}
              type="button"
              onClick={() => setSelectedDomain(domain)}
              aria-pressed={isSelected}
              className={`flex w-full items-center justify-between gap-3 px-3.5 py-2.5 text-left transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[var(--accent-primary)] ${
                isSelected
                  ? "bg-[var(--accent-soft-bg)]"
                  : "hover:bg-[var(--bg-elevated)]"
              }`}
            >
              <div className="flex min-w-0 items-center gap-2.5">
                <span className="font-mono inline-flex h-6 w-7 shrink-0 items-center justify-center rounded-sm border border-[var(--border-default)] bg-[var(--bg-surface)] text-[11px] font-semibold text-[var(--text-secondary)]">
                  {DOMAIN_META[domain].code}
                </span>
                <div className="min-w-0">
                  <span className="block truncate text-xs font-semibold text-[var(--text-primary)]">
                    {DOMAIN_META[domain].label}
                  </span>
                  <span className="block truncate text-[11px] text-[var(--text-secondary)]">
                    {DOMAIN_META[domain].subtitle}
                  </span>
                </div>
              </div>

              <div className="flex shrink-0 items-center gap-2">
                <span className="font-mono tabular-nums text-[11px] font-medium text-[var(--text-secondary)]">
                  {item.status === "SUCCEEDED"
                    ? `${item.matchCount ?? 0} matches · ${item.durationMs ?? 0}ms`
                    : item.status === "EMPTY"
                      ? `0 matches · ${item.durationMs ?? 0}ms`
                      : isError
                        ? "Unavailable"
                        : "Scanning"}
                </span>
                {isDone && (
                  <StatusDotIcon
                    filled
                    className="h-3.5 w-3.5 text-[var(--status-unsolved-accent)]"
                  />
                )}
                {isError && (
                  <AlertGeometricIcon className="h-3.5 w-3.5 text-[var(--status-solved-accent)]" />
                )}
                {isRunning && (
                  <StatusDotIcon className="h-3.5 w-3.5 text-[var(--accent-primary)]" />
                )}
              </div>
            </button>
          );
        })}
      </div>

      <div
        className="min-h-[3.25rem] rounded-sm border border-[var(--border-default)] bg-[var(--bg-subtle)] px-3.5 py-2 text-xs"
        aria-live="polite"
      >
        <p className="font-semibold text-[var(--text-primary)]">
          {DOMAIN_META[selectedDomain].label} ({selected.status})
        </p>
        <p className="mt-0.5 truncate text-[var(--text-secondary)]">
          {selected.errorMessage
            ? selected.errorMessage
            : selected.highlightTitle
              ? `Top signal: ${selected.highlightTitle}`
              : selected.queryUsed
                ? `Active query: "${selected.queryUsed}"`
                : "Preparing concurrent search query..."}
        </p>
      </div>
    </div>
  );
}

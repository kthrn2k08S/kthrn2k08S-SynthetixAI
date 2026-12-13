"use client";

import { useEffect } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import {
  CloseGeometricIcon,
  HistoryGeometricIcon,
  PlusGeometricIcon,
  SidebarRailIcon,
  TrashGeometricIcon,
} from "@/components/ui/Icons";
import type { SavedValidationRun } from "@/lib/history/validationHistory";

interface HistorySidebarProps {
  history: SavedValidationRun[];
  activeValidationId: string | null;
  desktopCollapsed: boolean;
  mobileOpen: boolean;
  onToggleDesktopCollapse: () => void;
  onCloseMobile: () => void;
  onNewValidation: () => void;
  onSelectHistory: (item: SavedValidationRun) => void;
  onDeleteHistory: (id: string) => void;
}

function formatHistoryDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Recent";
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function getVerdictBadgeMeta(item: SavedValidationRun): {
  tone: "unsolved" | "solved" | "saturated" | "neutral";
  label: string;
} {
  const verdict = item.report.verdict;
  if (!verdict) return { tone: "neutral", label: item.report.status };
  const pct = verdict.overallSimilarityPercentage;
  if (verdict.verdict === "UNSOLVED") {
    return { tone: "unsolved", label: `Unsolved · ${pct}%` };
  }
  const isSaturated = pct >= 80 || verdict.viabilityNoveltyRating <= 3;
  return isSaturated
    ? { tone: "saturated", label: `Saturated · ${pct}%` }
    : { tone: "solved", label: `Solved · ${pct}%` };
}

function HistoryListBody({
  history,
  activeValidationId,
  onNewValidation,
  onSelectHistory,
  onDeleteHistory,
}: {
  history: SavedValidationRun[];
  activeValidationId: string | null;
  onNewValidation: () => void;
  onSelectHistory: (item: SavedValidationRun) => void;
  onDeleteHistory: (id: string) => void;
}) {
  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-[var(--border-default)] p-3">
        <Button
          variant="primary"
          onClick={onNewValidation}
          className="w-full justify-center py-1.5 text-xs"
        >
          <PlusGeometricIcon className="h-3.5 w-3.5" />
          <span>New Validation</span>
        </Button>
      </div>

      <div className="flex items-center justify-between border-b border-[var(--border-default)] px-3.5 py-2 text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
        <span>Past Runs</span>
        <span className="font-mono tabular-nums">{history.length}</span>
      </div>

      <div className="courtroom-scroll flex-1 overflow-y-auto">
        {history.length === 0 ? (
          <div className="px-3.5 py-5 text-xs text-[var(--text-muted)]">
            No saved validations yet. Completed runs appear here.
          </div>
        ) : (
          <ul role="list" className="divide-y divide-[var(--border-default)]">
            {history.map((item) => {
              const isActive = item.id === activeValidationId;
              const badge = getVerdictBadgeMeta(item);
              const snippet = item.report.problemStatement.trim();

              return (
                <li
                  key={item.id}
                  className={`group relative transition-colors duration-150 ${
                    isActive
                      ? "bg-[var(--accent-soft-bg)]"
                      : "bg-[var(--bg-surface)] hover:bg-[var(--bg-elevated)]"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => onSelectHistory(item)}
                    aria-current={isActive ? "true" : undefined}
                    className="w-full px-3.5 py-3 pr-9 text-left focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[var(--accent-primary)]"
                  >
                    <p className="line-clamp-2 text-xs font-medium leading-snug text-[var(--text-primary)]">
                      {snippet}
                    </p>
                    <div className="mt-2 flex flex-wrap items-center gap-1.5">
                      <Badge tone={badge.tone} className="font-mono px-1.5 py-0 text-[10px]">
                        {badge.label}
                      </Badge>
                      {item.focusArea && (
                        <span className="max-w-[100px] truncate rounded-sm border border-[var(--border-default)] bg-[var(--bg-subtle)] px-1.5 py-0 text-[10px] font-medium text-[var(--text-secondary)]">
                          {item.focusArea}
                        </span>
                      )}
                    </div>
                    <div className="mt-1.5 font-mono text-[10px] text-[var(--text-muted)]">
                      {formatHistoryDate(item.savedAt)}
                    </div>
                  </button>

                  <button
                    type="button"
                    aria-label={`Delete saved validation: ${snippet.slice(0, 48)}`}
                    onClick={() => onDeleteHistory(item.id)}
                    className="tactile-btn absolute right-2 top-2.5 rounded-sm p-1 text-[var(--text-muted)] hover:bg-[var(--status-error-bg)] hover:text-[var(--status-error-text)] focus-visible:outline-2 focus-visible:outline-[var(--accent-primary)]"
                  >
                    <TrashGeometricIcon className="h-3.5 w-3.5" />
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </div>
  );
}

export function HistorySidebar({
  history,
  activeValidationId,
  desktopCollapsed,
  mobileOpen,
  onToggleDesktopCollapse,
  onCloseMobile,
  onNewValidation,
  onSelectHistory,
  onDeleteHistory,
}: HistorySidebarProps) {
  const reduceMotion = useReducedMotion();

  useEffect(() => {
    if (!mobileOpen) return;
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") onCloseMobile();
    };
    document.addEventListener("keydown", handleEscape);
    return () => document.removeEventListener("keydown", handleEscape);
  }, [mobileOpen, onCloseMobile]);

  return (
    <>
      <aside
        aria-label="Validation history sidebar"
        className={`hidden shrink-0 border-r border-[var(--border-default)] bg-[var(--bg-surface)] lg:sticky lg:top-14 lg:flex lg:h-[calc(100svh-3.5rem)] lg:flex-col ${
          desktopCollapsed ? "lg:w-12" : "lg:w-64"
        }`}
      >
        <div
          className={`flex items-center border-b border-[var(--border-default)] px-3 py-2 ${
            desktopCollapsed ? "justify-center" : "justify-between"
          }`}
        >
          {!desktopCollapsed && (
            <span className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
              Ledger
            </span>
          )}
          <button
            type="button"
            onClick={onToggleDesktopCollapse}
            aria-label={desktopCollapsed ? "Expand history sidebar" : "Collapse history sidebar"}
            aria-expanded={!desktopCollapsed}
            className="tactile-btn rounded-sm border border-transparent p-1 text-[var(--text-secondary)] hover:border-[var(--border-default)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] focus-visible:outline-2 focus-visible:outline-[var(--accent-primary)]"
          >
            <SidebarRailIcon collapsed={desktopCollapsed} className="h-4 w-4" />
          </button>
        </div>

        {desktopCollapsed ? (
          <div className="flex flex-col items-center gap-2.5 py-3">
            <button
              type="button"
              onClick={onNewValidation}
              aria-label="New Validation"
              title="New Validation"
              className="tactile-btn flex h-8 w-8 items-center justify-center rounded-sm bg-[var(--accent-primary)] text-[var(--accent-contrast)] hover:bg-[var(--accent-primary-hover)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent-primary)]"
            >
              <PlusGeometricIcon className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={onToggleDesktopCollapse}
              aria-label={`Open ${history.length} past runs`}
              title={`Past Runs (${history.length})`}
              className="tactile-btn flex h-8 w-8 items-center justify-center rounded-sm border border-[var(--border-default)] bg-[var(--bg-elevated)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] focus-visible:outline-2 focus-visible:outline-[var(--accent-primary)]"
            >
              <HistoryGeometricIcon className="h-4 w-4" />
            </button>
          </div>
        ) : (
          <HistoryListBody
            history={history}
            activeValidationId={activeValidationId}
            onNewValidation={onNewValidation}
            onSelectHistory={onSelectHistory}
            onDeleteHistory={onDeleteHistory}
          />
        )}
      </aside>

      <AnimatePresence>
        {mobileOpen && (
          <div
            className="fixed inset-0 z-50 flex lg:hidden"
            role="dialog"
            aria-modal="true"
            aria-label="Validation history"
          >
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.16 }}
              onClick={onCloseMobile}
              className="fixed inset-0 bg-neutral-950/50"
            />

            <motion.aside
              initial={
                reduceMotion
                  ? { opacity: 0 }
                  : { opacity: 0, transform: "translateX(-100%)" }
              }
              animate={{ opacity: 1, transform: "translateX(0%)" }}
              exit={
                reduceMotion
                  ? { opacity: 0 }
                  : { opacity: 0, transform: "translateX(-100%)" }
              }
              transition={{ duration: reduceMotion ? 0.12 : 0.2, ease: [0.23, 1, 0.32, 1] }}
              className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col border-r border-[var(--border-default)] bg-[var(--bg-surface)]"
            >
              <div className="flex items-center justify-between border-b border-[var(--border-default)] px-3.5 py-2.5">
                <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                  Validation History
                </span>
                <button
                  type="button"
                  onClick={onCloseMobile}
                  aria-label="Close history drawer"
                  className="tactile-btn rounded-sm p-1 text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)]"
                >
                  <CloseGeometricIcon className="h-4 w-4" />
                </button>
              </div>

              <div className="min-h-0 flex-1">
                <HistoryListBody
                  history={history}
                  activeValidationId={activeValidationId}
                  onNewValidation={() => {
                    onNewValidation();
                    onCloseMobile();
                  }}
                  onSelectHistory={(item) => {
                    onSelectHistory(item);
                    onCloseMobile();
                  }}
                  onDeleteHistory={onDeleteHistory}
                />
              </div>
            </motion.aside>
          </div>
        )}
      </AnimatePresence>
    </>
  );
}

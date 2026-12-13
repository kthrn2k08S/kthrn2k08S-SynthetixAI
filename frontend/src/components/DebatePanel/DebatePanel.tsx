"use client";

import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { ExportReportMenu } from "@/components/ExportReportMenu/ExportReportMenu";
import { Badge } from "@/components/ui/Badge";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import {
  DocumentGeometricIcon,
  ReplyQuoteIcon,
  ScaleGeometricIcon,
  StatusDotIcon,
} from "@/components/ui/Icons";
import type {
  DebateReplyTarget,
  DebateSpeakerRole,
  DebateTurn,
  OpponentArgument,
  ProponentArgument,
  ValidationReport,
  ValidationVerdict,
} from "@/lib/api/types";
import { fromValidationReport } from "@/lib/export/markdownReport";

type DebateTab = "PROPONENT" | "OPPONENT" | "JUDGE";
type ViewMode = "COURTROOM" | "TABS" | "COMPARE";

const TABS: {
  id: DebateTab;
  label: string;
  borderVar: string;
  tintVar: string;
}[] = [
  {
    id: "PROPONENT",
    label: "1. Proponent",
    borderVar: "var(--status-unsolved-border)",
    tintVar: "var(--status-unsolved-bg)",
  },
  {
    id: "OPPONENT",
    label: "2. Opponent",
    borderVar: "var(--status-solved-border)",
    tintVar: "var(--status-solved-bg)",
  },
  {
    id: "JUDGE",
    label: "3. Judge Synthesis",
    borderVar: "var(--accent-soft-border)",
    tintVar: "var(--accent-soft-bg)",
  },
];

interface DebatePanelProps {
  proponent: ProponentArgument | null;
  opponent: OpponentArgument | null;
  verdict: ValidationVerdict | null;
  rounds?: DebateTurn[];
  report?: ValidationReport | null;
  focusArea?: string | null;
}

function formatSpeakerLabel(role: DebateSpeakerRole): string {
  if (role === "PROPONENT") return "Proponent";
  if (role === "OPPONENT") return "Opponent";
  return "Judge";
}

function formatReplyLabel(target: DebateReplyTarget): string {
  if (target === "BOTH") return "Addressing Both Sides";
  if (target === "JUDGE") return "Replying to Judge";
  if (target === "PROPONENT") return "Replying to Proponent";
  return "Replying to Opponent";
}

function resolveSectionTitle(turn: DebateTurn): string {
  if (turn.roundKind === "OPENING") return "Round 1: Opening Statements";
  if (turn.roundKind === "INTERVENTION") return "Bench Intervention";
  if (turn.roundKind === "REBUTTAL") return "Round 2: Rebuttals";
  if (turn.roundKind === "RULING") return turn.roundLabel || "Bench Ruling";
  if (turn.roundKind === "CLOSING") return "Round 3: Closings";
  return turn.roundLabel;
}

function getSpeakerVisuals(role: DebateSpeakerRole) {
  if (role === "PROPONENT") {
    return {
      tone: "unsolved" as const,
      borderColor: "var(--status-unsolved-border)",
      bgSurface: "var(--status-unsolved-bg)",
      labelColor: "var(--status-unsolved-text)",
    };
  }
  if (role === "OPPONENT") {
    return {
      tone: "solved" as const,
      borderColor: "var(--status-solved-border)",
      bgSurface: "var(--status-solved-bg)",
      labelColor: "var(--status-solved-text)",
    };
  }
  return {
    tone: "accent" as const,
    borderColor: "var(--accent-soft-border)",
    bgSurface: "var(--accent-soft-bg)",
    labelColor: "var(--accent-primary)",
  };
}

export function DebatePanel({
  proponent,
  opponent,
  verdict,
  rounds = [],
  report = null,
  focusArea = null,
}: DebatePanelProps) {
  const hasRounds = rounds.length > 0;
  const [activeTab, setActiveTab] = useState<DebateTab>("PROPONENT");
  const [viewMode, setViewMode] = useState<ViewMode>(hasRounds ? "COURTROOM" : "TABS");
  const userSelectedModeRef = useRef(false);
  const [showSimpleExplain, setShowSimpleExplain] = useState(false);
  const reduceMotion = useReducedMotion();

  useEffect(() => {
    if (hasRounds && !userSelectedModeRef.current) {
      setViewMode("COURTROOM");
    }
  }, [hasRounds]);

  const selectViewMode = (mode: ViewMode) => {
    userSelectedModeRef.current = true;
    setViewMode(mode);
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLButtonElement>, index: number) => {
    let nextIndex: number | null = null;
    if (event.key === "ArrowRight") nextIndex = (index + 1) % TABS.length;
    if (event.key === "ArrowLeft") nextIndex = (index - 1 + TABS.length) % TABS.length;
    if (event.key === "Home") nextIndex = 0;
    if (event.key === "End") nextIndex = TABS.length - 1;
    if (nextIndex !== null) {
      event.preventDefault();
      const targetId = TABS[nextIndex].id;
      setActiveTab(targetId);
      document.getElementById(`debate-tab-${targetId}`)?.focus();
    }
  };

  const isCompletedById: Record<DebateTab, boolean> = {
    PROPONENT: Boolean(proponent),
    OPPONENT: Boolean(opponent),
    JUDGE: Boolean(verdict),
  };

  const exportSource =
    verdict !== null
      ? (report && fromValidationReport(report, focusArea)) || {
          proponent,
          opponent,
          rounds,
          verdict,
          focusArea,
        }
      : null;

  const topPivot = verdict
    ? [...verdict.recommendations].sort((a, b) => a.rank - b.rank)[0]
    : undefined;

  const plainVerdictText = verdict
    ? verdict.verdict === "UNSOLVED"
      ? `There is room to build this (${verdict.overallSimilarityPercentage}% overlap, ${verdict.viabilityNoveltyRating}/10 novelty). Existing tools touch nearby topics without solving your exact workflow.`
      : `Versions of this idea already exist (${verdict.overallSimilarityPercentage}% overlap, ${verdict.viabilityNoveltyRating}/10 novelty). Narrowing to a specific workflow wedge will help separate it.`
    : "";

  return (
    <Card>
      <CardHeader className="space-y-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-[var(--text-primary)]">
              Adversarial Debate Trio
            </h2>
            <p className="text-xs text-[var(--text-secondary)]">
              {hasRounds
                ? "Scrollable 3-person courtroom transcript with Judge intervention."
                : "Sequential deliberation: Proponent, Opponent, and Judge."}
            </p>
          </div>

          <div
            role="group"
            aria-label="Debate display layout"
            className="inline-flex rounded-sm border border-[var(--border-default)] bg-[var(--bg-subtle)] p-0.5"
          >
            {hasRounds && (
              <button
                type="button"
                aria-pressed={viewMode === "COURTROOM"}
                onClick={() => selectViewMode("COURTROOM")}
                className={`tactile-btn inline-flex items-center whitespace-nowrap rounded-sm px-2.5 py-1 text-xs font-medium ${
                  viewMode === "COURTROOM"
                    ? "bg-[var(--bg-surface)] text-[var(--text-primary)]"
                    : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                Courtroom
              </button>
            )}
            <button
              type="button"
              aria-pressed={viewMode === "TABS"}
              onClick={() => selectViewMode("TABS")}
              className={`tactile-btn inline-flex items-center whitespace-nowrap rounded-sm px-2.5 py-1 text-xs font-medium ${
                viewMode === "TABS"
                  ? "bg-[var(--bg-surface)] text-[var(--text-primary)]"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              Focused
            </button>
            <button
              type="button"
              aria-pressed={viewMode === "COMPARE"}
              onClick={() => selectViewMode("COMPARE")}
              className={`tactile-btn inline-flex items-center whitespace-nowrap rounded-sm px-2.5 py-1 text-xs font-medium ${
                viewMode === "COMPARE"
                  ? "bg-[var(--bg-surface)] text-[var(--text-primary)]"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              Compare All
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
          <button
            type="button"
            aria-expanded={showSimpleExplain}
            onClick={() => setShowSimpleExplain((prev) => !prev)}
            className={`tactile-btn inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border px-2.5 py-1.5 text-xs font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent-primary)] ${
              showSimpleExplain
                ? "border-[var(--accent-soft-border)] bg-[var(--accent-soft-bg)] text-[var(--accent-primary)]"
                : "border-[var(--border-default)] bg-[var(--bg-elevated)] text-[var(--text-primary)] hover:border-[var(--border-strong)] hover:bg-[var(--bg-subtle)]"
            }`}
          >
            <DocumentGeometricIcon className="h-3.5 w-3.5" />
            <span>Simple Explain</span>
          </button>

          {exportSource && <ExportReportMenu source={exportSource} align="right" />}
        </div>

        <AnimatePresence initial={false}>
          {showSimpleExplain && (
            <motion.div
              aria-label="Plain-English debate summary"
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
              transition={{ duration: reduceMotion ? 0.1 : 0.16, ease: [0.23, 1, 0.32, 1] }}
              style={{
                borderColor: "var(--accent-soft-border)",
                backgroundColor: "var(--accent-soft-bg)",
              }}
              className="space-y-2.5 rounded-md border p-3.5 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-[var(--accent-primary)]">
                  10-Second Plain-English Summary
                </span>
                <span className="font-mono text-[11px] text-[var(--text-muted)]">Plain view</span>
              </div>

              {verdict ? (
                <div className="space-y-2 text-[var(--text-primary)]">
                  <p className="leading-relaxed">
                    <span className="font-semibold">Bottom line: </span>
                    {plainVerdictText}
                  </p>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <div className="rounded-sm border border-[var(--border-default)] bg-[var(--bg-surface)] p-2.5">
                      <div className="font-semibold text-[var(--status-unsolved-text)]">
                        Why build it (Proponent)
                      </div>
                      <p className="mt-0.5 text-[var(--text-secondary)]">
                        {proponent?.thesis || "Waiting for supporter summary."}
                      </p>
                    </div>
                    <div className="rounded-sm border border-[var(--border-default)] bg-[var(--bg-surface)] p-2.5">
                      <div className="font-semibold text-[var(--status-solved-text)]">
                        Main catch (Opponent)
                      </div>
                      <p className="mt-0.5 text-[var(--text-secondary)]">
                        {opponent?.rebuttalToProponent ||
                          opponent?.thesis ||
                          "Waiting for critic rebuttal."}
                      </p>
                    </div>
                  </div>
                  {topPivot && (
                    <div className="rounded-sm border border-[var(--border-default)] bg-[var(--bg-surface)] p-2.5">
                      <span className="font-semibold text-[var(--accent-primary)]">
                        #1 Recommended Pivot:{" "}
                      </span>
                      <span className="font-medium text-[var(--text-primary)]">
                        {topPivot.title}
                      </span>
                      <span className="text-[var(--text-secondary)]">: {topPivot.action}</span>
                    </div>
                  )}
                </div>
              ) : (
                <p className="text-[var(--text-secondary)]">
                  Once the Judge finishes deliberation, the plain-English summary will appear here.
                </p>
              )}
            </motion.div>
          )}
        </AnimatePresence>

        {viewMode === "TABS" && (
          <div role="tablist" aria-label="Debate agent stages" className="flex flex-wrap gap-1.5">
            {TABS.map((tab, index) => {
              const selected = activeTab === tab.id;
              const done = isCompletedById[tab.id];
              return (
                <button
                  key={tab.id}
                  id={`debate-tab-${tab.id}`}
                  role="tab"
                  type="button"
                  aria-selected={selected}
                  aria-controls={`debate-panel-${tab.id}`}
                  tabIndex={selected ? 0 : -1}
                  onClick={() => setActiveTab(tab.id)}
                  onKeyDown={(e) => handleKeyDown(e, index)}
                  style={
                    selected
                      ? {
                          borderColor: tab.borderVar,
                          backgroundColor: tab.tintVar,
                        }
                      : undefined
                  }
                  className={`tactile-btn inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border px-3 py-1.5 text-xs font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent-primary)] ${
                    selected
                      ? "text-[var(--text-primary)]"
                      : "border-[var(--border-default)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:border-[var(--border-strong)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  {done && (
                    <StatusDotIcon
                      filled
                      className="h-3 w-3 text-[var(--status-unsolved-accent)]"
                    />
                  )}
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>
        )}
      </CardHeader>

      <CardBody className={viewMode === "COURTROOM" ? "p-0" : undefined}>
        {viewMode === "COURTROOM" ? (
          <CourtroomChat rounds={rounds} verdict={verdict} />
        ) : viewMode === "TABS" ? (
          <>
            {activeTab === "PROPONENT" && (
              <motion.div
                key="debate-PROPONENT"
                id="debate-panel-PROPONENT"
                role="tabpanel"
                aria-labelledby="debate-tab-PROPONENT"
                initial={
                  reduceMotion
                    ? { opacity: 0 }
                    : { opacity: 0, transform: "translateY(4px)" }
                }
                animate={{ opacity: 1, transform: "translateY(0px)" }}
                transition={{ duration: reduceMotion ? 0.1 : 0.16, ease: [0.23, 1, 0.32, 1] }}
              >
                <ProponentCard proponent={proponent} />
              </motion.div>
            )}

            {activeTab === "OPPONENT" && (
              <motion.div
                key="debate-OPPONENT"
                id="debate-panel-OPPONENT"
                role="tabpanel"
                aria-labelledby="debate-tab-OPPONENT"
                initial={
                  reduceMotion
                    ? { opacity: 0 }
                    : { opacity: 0, transform: "translateY(4px)" }
                }
                animate={{ opacity: 1, transform: "translateY(0px)" }}
                transition={{ duration: reduceMotion ? 0.1 : 0.16, ease: [0.23, 1, 0.32, 1] }}
              >
                <OpponentCard opponent={opponent} />
              </motion.div>
            )}

            {activeTab === "JUDGE" && (
              <motion.div
                key="debate-JUDGE"
                id="debate-panel-JUDGE"
                role="tabpanel"
                aria-labelledby="debate-tab-JUDGE"
                initial={
                  reduceMotion
                    ? { opacity: 0 }
                    : { opacity: 0, transform: "translateY(4px)" }
                }
                animate={{ opacity: 1, transform: "translateY(0px)" }}
                transition={{ duration: reduceMotion ? 0.1 : 0.16, ease: [0.23, 1, 0.32, 1] }}
              >
                <JudgeCard verdict={verdict} />
              </motion.div>
            )}
          </>
        ) : (
          <motion.div
            initial={
              reduceMotion ? { opacity: 0 } : { opacity: 0, transform: "translateY(4px)" }
            }
            animate={{ opacity: 1, transform: "translateY(0px)" }}
            transition={{ duration: reduceMotion ? 0.1 : 0.16, ease: [0.23, 1, 0.32, 1] }}
            className="space-y-3"
          >
            <ProponentCard proponent={proponent} compact />
            <OpponentCard opponent={opponent} compact />
            <JudgeCard verdict={verdict} />
          </motion.div>
        )}
      </CardBody>
    </Card>
  );
}

function CourtroomChat({
  rounds,
  verdict,
}: {
  rounds: DebateTurn[];
  verdict: ValidationVerdict | null;
}) {
  const reduceMotion = useReducedMotion();

  const lastHeadlineBySpeaker: Partial<Record<DebateSpeakerRole, string>> = {};
  const enrichedTurns = rounds.map((turn) => {
    let quotedClaim: string | null = null;
    if (turn.replyingTo === "PROPONENT" || turn.replyingTo === "OPPONENT" || turn.replyingTo === "JUDGE") {
      quotedClaim = lastHeadlineBySpeaker[turn.replyingTo] ?? null;
    } else if (turn.replyingTo === "BOTH") {
      const propPrev = lastHeadlineBySpeaker.PROPONENT;
      const oppPrev = lastHeadlineBySpeaker.OPPONENT;
      if (propPrev && oppPrev) {
        quotedClaim = `${propPrev.slice(0, 68)}... vs. ${oppPrev.slice(0, 68)}...`;
      }
    }
    lastHeadlineBySpeaker[turn.speaker] = turn.headline;
    return { turn, quotedClaim, sectionTitle: resolveSectionTitle(turn) };
  });

  const sections: {
    key: string;
    title: string;
    items: { turn: DebateTurn; quotedClaim: string | null }[];
  }[] = [];
  for (const item of enrichedTurns) {
    const existing = sections.find((s) => s.title === item.sectionTitle);
    if (existing) {
      existing.items.push({ turn: item.turn, quotedClaim: item.quotedClaim });
    } else {
      sections.push({
        key: `${item.turn.roundKind}-${item.sectionTitle}`,
        title: item.sectionTitle,
        items: [{ turn: item.turn, quotedClaim: item.quotedClaim }],
      });
    }
  }

  return (
    <div>
      <div
        data-testid="courtroom-chat"
        aria-label="Scrollable courtroom debate transcript"
        className="courtroom-scroll max-h-[560px] space-y-5 overflow-y-auto bg-[var(--bg-canvas)]/55 p-4 sm:p-5"
      >
        {sections.map((section) => (
          <div key={section.key} className="space-y-3">
            <div className="flex items-center gap-3">
              <div className="h-px flex-1 bg-[var(--border-default)]" />
              <h3 className="font-mono text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                {section.title}
              </h3>
              <div className="h-px flex-1 bg-[var(--border-default)]" />
            </div>

            <div className="space-y-3">
              {section.items.map(({ turn, quotedClaim }) => {
                const visuals = getSpeakerVisuals(turn.speaker);
                const isProponent = turn.speaker === "PROPONENT";
                const isJudge = turn.speaker === "JUDGE";

                const rowAlign = isJudge
                  ? "justify-center"
                  : isProponent
                    ? "justify-end"
                    : "justify-start";

                const bubbleWidth = isJudge ? "w-full max-w-[94%]" : "w-full max-w-[88%]";

                return (
                  <motion.div
                    key={turn.turnId}
                    data-speaker={turn.speaker}
                    initial={
                      reduceMotion
                        ? { opacity: 0 }
                        : { opacity: 0, transform: "translateY(4px)" }
                    }
                    animate={{ opacity: 1, transform: "translateY(0px)" }}
                    transition={{
                      duration: reduceMotion ? 0.1 : 0.18,
                      ease: [0.23, 1, 0.32, 1],
                    }}
                    className={`flex ${rowAlign}`}
                  >
                    <article
                      style={{
                        borderColor: visuals.borderColor,
                        backgroundColor: isJudge ? visuals.bgSurface : "var(--bg-surface)",
                      }}
                      className={`${bubbleWidth} rounded-md border p-3.5`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge tone={visuals.tone} className="font-mono text-[11px]">
                            {isJudge && <ScaleGeometricIcon className="h-3 w-3" />}
                            <span>{formatSpeakerLabel(turn.speaker)}</span>
                          </Badge>
                          <span className="font-mono tabular-nums text-[10px] font-medium text-[var(--text-muted)]">
                            R{turn.roundNumber}
                          </span>
                        </div>

                        {turn.replyingTo && (
                          <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[var(--text-secondary)]">
                            <ReplyQuoteIcon className="h-3 w-3 shrink-0" />
                            <span>{formatReplyLabel(turn.replyingTo)}</span>
                          </span>
                        )}
                      </div>

                      {quotedClaim && (
                        <blockquote className="mt-2 rounded-sm border border-[var(--border-default)] bg-[var(--bg-subtle)] px-3 py-1.5 text-[11px] leading-snug text-[var(--text-secondary)]">
                          <p className="pl-2 -indent-1.5">
                            &ldquo;{quotedClaim}&rdquo;
                          </p>
                        </blockquote>
                      )}

                      <p className="mt-2 text-sm font-semibold leading-snug text-[var(--text-primary)]">
                        {turn.headline}
                      </p>

                      {turn.summary && turn.summary !== turn.headline && (
                        <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                          {turn.summary}
                        </p>
                      )}

                      {turn.points.length > 0 && (
                        <ul className="mt-2 list-disc space-y-1 pl-4 text-xs leading-relaxed text-[var(--text-secondary)]">
                          {turn.points.slice(0, 4).map((pt) => (
                            <li key={pt}>{pt}</li>
                          ))}
                        </ul>
                      )}

                      {turn.citedEvidenceIds.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {turn.citedEvidenceIds.map((eid) => (
                            <span
                              key={eid}
                              className="rounded-sm border border-[var(--border-default)] bg-[var(--bg-subtle)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--text-muted)]"
                            >
                              {eid}
                            </span>
                          ))}
                        </div>
                      )}
                    </article>
                  </motion.div>
                );
              })}
            </div>
          </div>
        ))}

        {verdict && (
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <div className="h-px flex-1 bg-[var(--border-default)]" />
              <h3 className="font-mono text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                Final Verdict
              </h3>
              <div className="h-px flex-1 bg-[var(--border-default)]" />
            </div>

            <div className="flex justify-center">
              <div
                style={{
                  borderColor: "var(--accent-soft-border)",
                  backgroundColor: "var(--accent-soft-bg)",
                }}
                className="w-full max-w-[94%] rounded-md border p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge tone="accent" className="font-mono text-[11px]">
                    <ScaleGeometricIcon className="h-3 w-3" />
                    <span>Judge Final Ruling</span>
                  </Badge>
                  <span className="font-mono tabular-nums text-[11px] font-medium text-[var(--accent-primary)]">
                    {verdict.overallSimilarityPercentage}% Similarity ·{" "}
                    {verdict.viabilityNoveltyRating}/10 Viability
                  </span>
                </div>
                <p className="mt-2.5 text-xs leading-relaxed text-[var(--text-primary)] sm:text-sm">
                  {verdict.judgeSynthesis}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-default)] bg-[var(--bg-surface)] px-4 py-2 text-[11px] text-[var(--text-muted)]">
        <span className="font-mono tabular-nums">
          {rounds.length} transcript turn{rounds.length === 1 ? "" : "s"}
        </span>
        <span className="font-mono">Proponent (Right) · Opponent (Left) · Judge (Bench)</span>
      </div>
    </div>
  );
}

function ProponentCard({
  proponent,
  compact = false,
}: {
  proponent: ProponentArgument | null;
  compact?: boolean;
}) {
  return (
    <div
      style={{ borderColor: "var(--status-unsolved-border)" }}
      className="rounded-md border bg-[var(--bg-subtle)]/55 p-4"
    >
      {proponent ? (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Badge tone="unsolved">Feasibility Advocate</Badge>
            <span className="font-mono text-[11px] font-medium text-[var(--status-unsolved-text)]">
              Completed
            </span>
          </div>
          <p className="text-sm font-medium text-[var(--text-primary)]">{proponent.thesis}</p>
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
              Supporting Points
            </h3>
            <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
              {(compact ? proponent.supportingPoints.slice(0, 3) : proponent.supportingPoints).map(
                (pt) => (
                  <li key={pt}>{pt}</li>
                )
              )}
            </ul>
          </div>
          {!compact && (
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                Feasibility Highlights
              </h3>
              <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
                {proponent.feasibilityHighlights.map((hl) => (
                  <li key={hl}>{hl}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      ) : (
        <p className="text-sm text-[var(--text-secondary)]">Awaiting Proponent stage...</p>
      )}
    </div>
  );
}

function OpponentCard({
  opponent,
  compact = false,
}: {
  opponent: OpponentArgument | null;
  compact?: boolean;
}) {
  return (
    <div
      style={{ borderColor: "var(--status-solved-border)" }}
      className="rounded-md border bg-[var(--bg-subtle)]/55 p-4"
    >
      {opponent ? (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Badge tone="solved">Adversarial Critic</Badge>
            <span className="font-mono text-[11px] font-medium text-[var(--status-solved-text)]">
              Completed
            </span>
          </div>
          <p className="text-sm font-medium text-[var(--text-primary)]">{opponent.thesis}</p>
          <div
            style={{
              borderColor: "var(--status-solved-border)",
              backgroundColor: "var(--status-solved-bg)",
            }}
            className="rounded-sm border p-3"
          >
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--status-solved-text)]">
              Direct Rebuttal to Proponent
            </h3>
            <p className="mt-1 text-xs leading-relaxed text-[var(--text-primary)] sm:text-sm">
              {opponent.rebuttalToProponent}
            </p>
          </div>
          <div className={compact ? "space-y-3" : "grid gap-4 sm:grid-cols-2"}>
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                Flaws & Risks
              </h3>
              <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
                {(compact ? opponent.flawsAndRisks.slice(0, 3) : opponent.flawsAndRisks).map(
                  (flaw) => (
                    <li key={flaw}>{flaw}</li>
                  )
                )}
              </ul>
            </div>
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                Saturation & Duplicate Signals
              </h3>
              <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
                {(compact
                  ? opponent.saturationSignals.slice(0, 2)
                  : opponent.saturationSignals
                ).map((sig) => (
                  <li key={sig}>{sig}</li>
                ))}
                {opponent.duplicateProjects.map((dup) => (
                  <li key={dup} className="font-medium text-[var(--text-primary)]">
                    Duplicate: {dup}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      ) : (
        <p className="text-sm text-[var(--text-secondary)]">Awaiting Opponent stage...</p>
      )}
    </div>
  );
}

function JudgeCard({ verdict }: { verdict: ValidationVerdict | null }) {
  return (
    <div
      style={{ borderColor: "var(--accent-soft-border)" }}
      className="rounded-md border bg-[var(--bg-subtle)]/55 p-4"
    >
      {verdict ? (
        <div className="space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Badge tone="accent">Final Synthesis</Badge>
            <span className="font-mono text-[11px] font-medium text-[var(--accent-primary)]">
              Completed
            </span>
          </div>
          <p className="text-sm leading-relaxed text-[var(--text-primary)]">
            {verdict.judgeSynthesis}
          </p>
        </div>
      ) : (
        <p className="text-sm text-[var(--text-secondary)]">Awaiting Judge synthesis...</p>
      )}
    </div>
  );
}

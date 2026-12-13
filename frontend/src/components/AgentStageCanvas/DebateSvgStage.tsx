"use client";

import { useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { StatusDotIcon } from "@/components/ui/Icons";
import type { OpponentArgument, ProponentArgument } from "@/lib/api/types";

export type DebateStageSpeaker = "PROPONENT" | "OPPONENT" | "JUDGE";

interface DebateSvgStageProps {
  activeStage: DebateStageSpeaker;
  proponent: ProponentArgument | null;
  opponent: OpponentArgument | null;
  isCompleted: boolean;
}

const SPEAKERS: {
  id: DebateStageSpeaker;
  step: string;
  title: string;
  roleLabel: string;
  accent: string;
  bgTint: string;
}[] = [
  {
    id: "PROPONENT",
    step: "01",
    title: "Proponent",
    roleLabel: "Feasibility & Strengths",
    accent: "var(--status-unsolved-accent)",
    bgTint: "var(--status-unsolved-bg)",
  },
  {
    id: "OPPONENT",
    step: "02",
    title: "Opponent",
    roleLabel: "Flaws & Saturation",
    accent: "var(--status-solved-accent)",
    bgTint: "var(--status-solved-bg)",
  },
  {
    id: "JUDGE",
    step: "03",
    title: "Judge",
    roleLabel: "Intervention & Verdict",
    accent: "var(--accent-primary)",
    bgTint: "var(--accent-soft-bg)",
  },
];

function CharacterMark({
  id,
  accent,
  bgTint,
}: {
  id: DebateStageSpeaker;
  accent: string;
  bgTint: string;
}) {
  if (id === "PROPONENT") {
    return (
      <svg viewBox="0 0 28 28" className="h-7 w-7 shrink-0" fill="none" stroke={accent} strokeWidth={1.15} aria-hidden="true">
        <path d="M14 3.5L23 7V13.5C23 19.2 19 23.2 14 25C9 23.2 5 19.2 5 13.5V7L14 3.5Z" fill={bgTint} />
        <path d="M10.5 14L13 16.5L18 11.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (id === "OPPONENT") {
    return (
      <svg viewBox="0 0 28 28" className="h-7 w-7 shrink-0" fill="none" stroke={accent} strokeWidth={1.15} aria-hidden="true">
        <circle cx="13" cy="13" r="7" fill={bgTint} />
        <path d="M18.2 18.2L24 24M13 9.5V13.8M13 16.2H13.01" strokeLinecap="round" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 28 28" className="h-7 w-7 shrink-0" fill="none" stroke={accent} strokeWidth={1.15} aria-hidden="true">
      <path d="M14 4.5V22.5M7 9H21M9 22.5H19" strokeLinecap="round" />
      <path d="M7 9L4.5 15.5H9.5L7 9ZM21 9L18.5 15.5H23.5L21 9Z" fill={bgTint} strokeLinejoin="round" />
    </svg>
  );
}

export function DebateSvgStage({
  activeStage,
  proponent,
  opponent,
  isCompleted,
}: DebateSvgStageProps) {
  const [selected, setSelected] = useState<DebateStageSpeaker>(activeStage);
  const reduceMotion = useReducedMotion();

  const stageOrder: Record<DebateStageSpeaker, number> = {
    PROPONENT: 0,
    OPPONENT: 1,
    JUDGE: 2,
  };

  const previewText =
    selected === "PROPONENT"
      ? proponent?.thesis || "Evaluating technical feasibility and unique builder strengths..."
      : selected === "OPPONENT"
        ? opponent?.thesis || "Testing claims against duplicate projects and saturation signals..."
        : isCompleted
          ? "Synthesized courtroom rounds and evidence into verdict, scores, and 10 ranked pivots."
          : "Weighing Proponent and Opponent rounds against retrieved prior art...";

  return (
    <div className="space-y-4">
      <div>
        <p className="text-sm font-semibold text-[var(--text-primary)]">
          Adversarial Debate Trio: Sequential Deliberation
        </p>
        <p className="text-xs text-[var(--text-secondary)]">
          Proponent, Opponent, and Judge across courtroom rounds. Select a speaker row to inspect thesis progress.
        </p>
      </div>

      <div className="divide-y divide-[var(--border-default)] rounded-md border border-[var(--border-default)] bg-[var(--bg-canvas)]">
        {SPEAKERS.map((speaker) => {
          const isCurrent = !isCompleted && activeStage === speaker.id;
          const isDone =
            isCompleted || stageOrder[activeStage] > stageOrder[speaker.id];
          const isInspected = selected === speaker.id;

          return (
            <motion.button
              key={speaker.id}
              type="button"
              onClick={() => setSelected(speaker.id)}
              animate={
                reduceMotion
                  ? { opacity: isCurrent || isDone ? 1 : 0.7 }
                  : { opacity: isCurrent || isDone ? 1 : 0.7 }
              }
              transition={{ duration: 0.18, ease: [0.23, 1, 0.32, 1] }}
              aria-pressed={isInspected}
              className={`flex w-full items-center justify-between gap-3 px-3.5 py-2.5 text-left transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[var(--accent-primary)] ${
                isCurrent || isInspected
                  ? "bg-[var(--accent-soft-bg)]"
                  : "hover:bg-[var(--bg-elevated)]"
              }`}
            >
              <div className="flex min-w-0 items-center gap-3">
                <CharacterMark id={speaker.id} accent={speaker.accent} bgTint={speaker.bgTint} />
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[11px] font-medium text-[var(--text-muted)]">
                      {speaker.step}
                    </span>
                    <span className="text-xs font-semibold text-[var(--text-primary)]">
                      {speaker.title}
                    </span>
                  </div>
                  <p className="text-[11px] text-[var(--text-secondary)]">{speaker.roleLabel}</p>
                </div>
              </div>

              <div className="flex shrink-0 items-center gap-2">
                <span className="font-mono text-[11px] font-medium text-[var(--accent-primary)]">
                  {isDone ? "Completed" : isCurrent ? "Speaking" : "Queued"}
                </span>
                <StatusDotIcon
                  filled={isDone}
                  className="h-3.5 w-3.5"
                  style={{ color: isDone ? "var(--status-unsolved-accent)" : speaker.accent }}
                />
              </div>
            </motion.button>
          );
        })}
      </div>

      <div
        className="min-h-[3.25rem] rounded-sm border border-[var(--border-default)] bg-[var(--bg-subtle)] px-3.5 py-2 text-xs"
        aria-live="polite"
      >
        <p className="font-semibold text-[var(--text-primary)]">{selected} Stage</p>
        <p className="mt-0.5 text-[var(--text-secondary)]">{previewText}</p>
      </div>
    </div>
  );
}

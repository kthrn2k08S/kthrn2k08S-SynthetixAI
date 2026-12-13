"use client";

import { motion, useReducedMotion } from "motion/react";
import { ExportReportMenu } from "@/components/ExportReportMenu/ExportReportMenu";
import { Badge } from "@/components/ui/Badge";
import { AlertGeometricIcon, StatusDotIcon } from "@/components/ui/Icons";
import type { ValidationReport, ValidationVerdict } from "@/lib/api/types";
import { fromValidationReport } from "@/lib/export/markdownReport";

interface RadialMeterProps {
  value: number;
  max: number;
  accentColor: string;
  label: string;
  displayValue: string;
  displaySuffix?: string;
}

function RadialMeter({
  value,
  max,
  accentColor,
  label,
  displayValue,
  displaySuffix,
}: RadialMeterProps) {
  const radius = 32;
  const circumference = 2 * Math.PI * radius;
  const clampedRatio = Math.max(0, Math.min(1, value / max));
  const strokeDashoffset = circumference * (1 - clampedRatio);

  return (
    <div className="relative flex h-20 w-20 shrink-0 items-center justify-center">
      <svg viewBox="0 0 80 80" className="h-full w-full -rotate-90" aria-hidden="true">
        <circle
          cx="40"
          cy="40"
          r={radius}
          fill="none"
          stroke="var(--meter-track)"
          strokeWidth="5"
        />
        <circle
          cx="40"
          cy="40"
          r={radius}
          fill="none"
          stroke={accentColor}
          strokeWidth="5"
          strokeLinecap="butt"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          style={{ transition: "stroke-dashoffset 400ms var(--ease-out)" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="font-mono tabular-nums text-base font-semibold leading-none text-[var(--text-primary)]">
          {displayValue}
        </span>
        {displaySuffix && (
          <span className="mt-0.5 font-mono text-[10px] font-medium text-[var(--text-muted)]">
            {displaySuffix}
          </span>
        )}
        <span className="sr-only">{label}</span>
      </div>
    </div>
  );
}

interface VerdictSummaryPanelProps {
  verdict: ValidationVerdict;
  report?: ValidationReport | null;
  focusArea?: string | null;
}

export function VerdictSummaryPanel({
  verdict,
  report = null,
  focusArea = null,
}: VerdictSummaryPanelProps) {
  const reduceMotion = useReducedMotion();
  const isSolved = verdict.verdict === "ALREADY_SOLVED";
  const isSaturated =
    isSolved &&
    (verdict.overallSimilarityPercentage >= 80 || verdict.viabilityNoveltyRating <= 3);

  const pct = verdict.overallSimilarityPercentage;

  const variant = !isSolved
    ? {
        tone: "unsolved" as const,
        badgeLabel: `Unsolved Opportunity · ${pct}% Match`,
        subtitle: "Clear differentiation wedge detected",
        borderColor: "var(--status-unsolved-border)",
        bgSurface: "var(--status-unsolved-bg)",
        accentColor: "var(--status-unsolved-accent)",
        textColor: "var(--status-unsolved-text)",
        isAlert: false,
      }
    : isSaturated
      ? {
          tone: "saturated" as const,
          badgeLabel: `Already Solved · Saturated · ${pct}% Match`,
          subtitle: "Crowded prior art, strong pivot advised",
          borderColor: "var(--status-saturated-border)",
          bgSurface: "var(--status-saturated-bg)",
          accentColor: "var(--status-saturated-accent)",
          textColor: "var(--status-saturated-text)",
          isAlert: true,
        }
      : {
          tone: "solved" as const,
          badgeLabel: `Already Solved · ${pct}% Match`,
          subtitle: "Significant existing overlap found",
          borderColor: "var(--status-solved-border)",
          bgSurface: "var(--status-solved-bg)",
          accentColor: "var(--status-solved-accent)",
          textColor: "var(--status-solved-text)",
          isAlert: true,
        };

  const exportSource = (report && fromValidationReport(report, focusArea)) || {
    verdict,
    focusArea,
  };

  return (
    <motion.section
      aria-label="Validation Verdict Hero"
      initial={
        reduceMotion
          ? { opacity: 0 }
          : { opacity: 0, transform: "translateY(6px)" }
      }
      animate={{ opacity: 1, transform: "translateY(0px)" }}
      transition={{ duration: reduceMotion ? 0.12 : 0.2, ease: [0.23, 1, 0.32, 1] }}
      style={{
        borderColor: variant.borderColor,
        boxShadow: "var(--shadow-hero)",
        backgroundColor: variant.bgSurface,
      }}
      className="rounded-md border p-5"
    >
      <div className="space-y-4">
        <div className="space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Badge tone={variant.tone} className="font-mono">
              {variant.isAlert ? (
                <AlertGeometricIcon className="h-3.5 w-3.5" />
              ) : (
                <StatusDotIcon filled className="h-3.5 w-3.5" />
              )}
              {variant.badgeLabel}
            </Badge>
            <ExportReportMenu source={exportSource} align="right" />
          </div>

          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-lg font-semibold tracking-[-0.02em] text-[var(--text-primary)]">
              Validation Verdict
            </h2>
            <span className="text-xs font-medium" style={{ color: variant.textColor }}>
              {variant.subtitle}
            </span>
          </div>

          <p className="text-sm leading-relaxed text-[var(--text-secondary)]">
            {verdict.verdictRationale}
          </p>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div className="flex items-center gap-3.5 rounded-md border border-[var(--border-default)] bg-[var(--bg-surface)] p-3.5">
            <RadialMeter
              value={verdict.overallSimilarityPercentage}
              max={100}
              accentColor={variant.accentColor}
              label={`Similarity ${verdict.overallSimilarityPercentage}%`}
              displayValue={`${verdict.overallSimilarityPercentage}%`}
            />
            <div className="min-w-0 flex-1 space-y-2">
              <div className="text-xs font-semibold text-[var(--text-primary)]">
                Prior-Art Similarity
              </div>
              <div
                role="progressbar"
                aria-label="Overall prior-art similarity percentage"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={verdict.overallSimilarityPercentage}
                className="h-1.5 w-full overflow-hidden rounded-sm bg-[var(--meter-track)]"
              >
                <div
                  className="h-full transition-[width] duration-300"
                  style={{
                    width: `${verdict.overallSimilarityPercentage}%`,
                    backgroundColor: variant.accentColor,
                  }}
                />
              </div>
              <p className="text-[11px] text-[var(--text-muted)]">
                {verdict.overallSimilarityPercentage >= 75
                  ? "Heavy conceptual overlap"
                  : verdict.overallSimilarityPercentage >= 45
                    ? "Moderate adjacent overlap"
                    : "Low direct overlap"}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3.5 rounded-md border border-[var(--border-default)] bg-[var(--bg-surface)] p-3.5">
            <RadialMeter
              value={verdict.viabilityNoveltyRating}
              max={10}
              accentColor={variant.accentColor}
              label={`Viability ${verdict.viabilityNoveltyRating} out of 10`}
              displayValue={`${verdict.viabilityNoveltyRating}`}
              displaySuffix="/ 10"
            />
            <div className="min-w-0 flex-1 space-y-1">
              <div className="text-xs font-semibold text-[var(--text-primary)]">
                Viability / Novelty
              </div>
              <div className="font-mono tabular-nums text-xs font-medium text-[var(--text-secondary)]">
                Score {verdict.viabilityNoveltyRating} of 10
              </div>
              <p className="text-[11px] text-[var(--text-muted)]">
                {verdict.viabilityNoveltyRating >= 7
                  ? "Strong differentiation"
                  : verdict.viabilityNoveltyRating >= 4
                    ? "Needs sharper niche"
                    : "High overlap risk"}
              </p>
            </div>
          </div>
        </div>
      </div>
    </motion.section>
  );
}

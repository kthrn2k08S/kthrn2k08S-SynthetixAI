"use client";

import { useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { ChevronGeometricIcon } from "@/components/ui/Icons";
import type { ActionableRecommendation } from "@/lib/api/types";

interface RecommendationsPanelProps {
  validationId: string;
  recommendations: ActionableRecommendation[];
}

export function RecommendationsPanel({
  validationId,
  recommendations,
}: RecommendationsPanelProps) {
  const sorted = [...recommendations].sort((a, b) => a.rank - b.rank);

  return (
    <Card>
      <CardHeader className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-semibold text-[var(--text-primary)]">
          Actionable Differentiation Recommendations
        </h2>
        <Badge tone="accent" className="font-mono">
          {sorted.length} Ranked Moves
        </Badge>
      </CardHeader>

      <RecommendationsBody key={validationId} sorted={sorted} />
    </Card>
  );
}

function RecommendationsBody({ sorted }: { sorted: ActionableRecommendation[] }) {
  const [showAll, setShowAll] = useState(false);
  const reduceMotion = useReducedMotion();

  const topThree = sorted.slice(0, 3);
  const remaining = sorted.slice(3);

  return (
    <CardBody className="space-y-4 p-0">
      <ol className="divide-y divide-[var(--border-default)]">
        {topThree.map((rec) => (
          <li key={rec.rank} className="px-5 py-4">
            <RecommendationContent rec={rec} />
          </li>
        ))}

        <AnimatePresence initial={false}>
          {showAll &&
            remaining.map((rec, idx) => (
              <motion.li
                key={rec.rank}
                initial={
                  reduceMotion
                    ? { opacity: 0 }
                    : { opacity: 0, transform: "translateY(6px)" }
                }
                animate={{ opacity: 1, transform: "translateY(0px)" }}
                exit={
                  reduceMotion
                    ? { opacity: 0 }
                    : { opacity: 0, transform: "translateY(-4px)" }
                }
                transition={{
                  duration: reduceMotion ? 0.12 : 0.18,
                  delay: reduceMotion ? 0 : Math.min(idx * 0.03, 0.15),
                  ease: [0.23, 1, 0.32, 1],
                }}
                className="px-5 py-4"
              >
                <RecommendationContent rec={rec} />
              </motion.li>
            ))}
        </AnimatePresence>
      </ol>

      {remaining.length > 0 && (
        <div className="border-t border-[var(--border-default)] px-5 py-3">
          <Button
            variant="secondary"
            aria-expanded={showAll}
            onClick={() => setShowAll((prev) => !prev)}
            className="text-xs"
          >
            <ChevronGeometricIcon
              className={`h-3.5 w-3.5 transition-transform duration-150 ${
                showAll ? "rotate-180" : ""
              }`}
            />
            <span>
              {showAll
                ? "Show Fewer Recommendations"
                : `Show ${remaining.length} More Recommendations`}
            </span>
          </Button>
        </div>
      )}
    </CardBody>
  );
}

function RecommendationContent({ rec }: { rec: ActionableRecommendation }) {
  return (
    <div className="flex items-start gap-3">
      <span className="font-mono tabular-nums flex h-6 w-6 shrink-0 items-center justify-center rounded-sm border border-[var(--border-default)] bg-[var(--bg-subtle)] text-xs font-semibold text-[var(--text-primary)]">
        {String(rec.rank).padStart(2, "0")}
      </span>
      <div className="min-w-0 flex-1 space-y-1">
        <h3 className="text-sm font-semibold text-[var(--text-primary)]">{rec.title}</h3>
        <p className="text-sm leading-relaxed text-[var(--text-secondary)]">{rec.action}</p>
        <p className="text-xs text-[var(--text-muted)]">
          <span className="font-medium text-[var(--text-primary)]">Differentiation impact:</span>{" "}
          {rec.differentiationImpact}
        </p>
      </div>
    </div>
  );
}

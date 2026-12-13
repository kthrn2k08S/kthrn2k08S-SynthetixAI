"use client";

import { useState, type KeyboardEvent } from "react";
import { motion, useReducedMotion } from "motion/react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { ExternalArrowIcon } from "@/components/ui/Icons";
import { isSafeHttpUrl } from "@/lib/api/client";
import type { MatchedPriorArt, SourceDomain } from "@/lib/api/types";

type DomainFilter = "ALL" | SourceDomain;

const DOMAIN_TABS: { id: DomainFilter; label: string }[] = [
  { id: "ALL", label: "All Sources" },
  { id: "GITHUB", label: "GitHub" },
  { id: "ACADEMIC", label: "Academic" },
  { id: "GOOGLE_SCHOLAR", label: "Google Scholar" },
  { id: "PATENT", label: "Patent" },
  { id: "MARKET_NEWS", label: "Market/News" },
];

const DOMAIN_LABELS: Record<SourceDomain, { code: string; label: string }> = {
  GITHUB: { code: "GH", label: "GitHub" },
  ACADEMIC: { code: "AC", label: "Academic" },
  GOOGLE_SCHOLAR: { code: "GS", label: "Google Scholar" },
  PATENT: { code: "PT", label: "Patent" },
  MARKET_NEWS: { code: "MK", label: "Market/News" },
};

function DomainBadge({ domain }: { domain: SourceDomain }) {
  const meta = DOMAIN_LABELS[domain];
  return (
    <Badge tone="neutral">
      <span className="font-mono text-[10px] font-semibold text-[var(--text-muted)]">
        {meta.code}
      </span>
      <span>{meta.label}</span>
    </Badge>
  );
}

export function PriorArtList({ items }: { items: MatchedPriorArt[] }) {
  const [activeDomain, setActiveDomain] = useState<DomainFilter>("ALL");
  const reduceMotion = useReducedMotion();

  const sortedItems = [...items].sort((a, b) => b.similarityScore - a.similarityScore);
  const visibleItems =
    activeDomain === "ALL"
      ? sortedItems
      : sortedItems.filter((item) => item.sourceDomain === activeDomain);

  const handleKeyDown = (event: KeyboardEvent<HTMLButtonElement>, index: number) => {
    let nextIndex: number | null = null;
    if (event.key === "ArrowRight") nextIndex = (index + 1) % DOMAIN_TABS.length;
    if (event.key === "ArrowLeft") nextIndex = (index - 1 + DOMAIN_TABS.length) % DOMAIN_TABS.length;
    if (event.key === "Home") nextIndex = 0;
    if (event.key === "End") nextIndex = DOMAIN_TABS.length - 1;
    if (nextIndex !== null) {
      event.preventDefault();
      setActiveDomain(DOMAIN_TABS[nextIndex].id);
      const nextBtn = document.getElementById(`prior-tab-${DOMAIN_TABS[nextIndex].id}`);
      nextBtn?.focus();
    }
  };

  return (
    <Card>
      <CardHeader className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-[var(--text-primary)]">
            Matched Prior Art & Existing Solutions
          </h2>
          <span className="font-mono tabular-nums text-xs text-[var(--text-muted)]">
            {visibleItems.length} match{visibleItems.length === 1 ? "" : "es"} shown
          </span>
        </div>

        <div
          role="tablist"
          aria-label="Filter prior art by domain"
          className="flex flex-wrap gap-1.5"
        >
          {DOMAIN_TABS.map((tab, index) => {
            const selected = activeDomain === tab.id;
            const count =
              tab.id === "ALL"
                ? sortedItems.length
                : sortedItems.filter((i) => i.sourceDomain === tab.id).length;
            return (
              <button
                key={tab.id}
                id={`prior-tab-${tab.id}`}
                role="tab"
                type="button"
                aria-selected={selected}
                tabIndex={selected ? 0 : -1}
                onClick={() => setActiveDomain(tab.id)}
                onKeyDown={(e) => handleKeyDown(e, index)}
                className={`tactile-btn inline-flex items-center gap-1 whitespace-nowrap rounded-sm border px-2.5 py-1 text-xs font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent-primary)] ${
                  selected
                    ? "border-[var(--accent-soft-border)] bg-[var(--accent-soft-bg)] text-[var(--accent-primary)]"
                    : "border-[var(--border-default)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:border-[var(--border-strong)] hover:text-[var(--text-primary)]"
                }`}
              >
                <span>{tab.label}</span>
                <span className="font-mono tabular-nums text-[11px]">({count})</span>
              </button>
            );
          })}
        </div>
      </CardHeader>

      <CardBody>
        <motion.div
          key={activeDomain}
          initial={reduceMotion ? { opacity: 0 } : { opacity: 0, transform: "translateY(4px)" }}
          animate={{ opacity: 1, transform: "translateY(0px)" }}
          transition={{ duration: reduceMotion ? 0.1 : 0.16, ease: [0.23, 1, 0.32, 1] }}
        >
          {visibleItems.length === 0 ? (
            <div role="status" className="rounded-sm bg-[var(--bg-subtle)] p-5 text-center">
              <p className="text-sm font-medium text-[var(--text-primary)]">
                No close matches found in this domain.
              </p>
              <p className="mt-1 text-xs text-[var(--text-secondary)]">
                Select another source tab above to inspect evidence from the remaining retrieval agents.
              </p>
            </div>
          ) : (
            <ul role="list" className="divide-y divide-[var(--border-default)]">
              {visibleItems.map((item) => (
                <li key={item.evidenceId} className="py-4 first:pt-0 last:pb-0">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <DomainBadge domain={item.sourceDomain} />
                      <span className="font-mono text-xs text-[var(--text-muted)]">
                        {item.canonicalIdentifier}
                      </span>
                    </div>
                    <Badge tone="accent" className="font-mono">
                      {item.similarityScore}% topic overlap
                    </Badge>
                  </div>

                  <h3 className="mt-2 text-sm font-semibold text-[var(--text-primary)]">
                    {isSafeHttpUrl(item.canonicalUrl) ? (
                      <a
                        href={item.canonicalUrl.trim()}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 hover:text-[var(--accent-primary)] hover:underline"
                      >
                        <span>{item.title}</span>
                        <ExternalArrowIcon className="h-3.5 w-3.5 shrink-0" />
                      </a>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 text-[var(--text-primary)]">
                        {item.title}
                      </span>
                    )}
                  </h3>

                  <p className="mt-1 text-sm leading-relaxed text-[var(--text-secondary)]">
                    {item.summary}
                  </p>
                  <p className="mt-1.5 text-xs text-[var(--text-primary)]">
                    <span className="font-medium">Overlap:</span> {item.overlapReason}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </motion.div>
      </CardBody>
    </Card>
  );
}

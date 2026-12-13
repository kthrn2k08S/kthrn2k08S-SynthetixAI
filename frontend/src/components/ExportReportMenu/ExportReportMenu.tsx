"use client";

import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import {
  ChevronGeometricIcon,
  CopyGeometricIcon,
  DocumentGeometricIcon,
  DownloadGeometricIcon,
  StatusDotIcon,
} from "@/components/ui/Icons";
import {
  buildAiPromptExport,
  buildValidationReportMarkdown,
  type ExportReportSource,
} from "@/lib/export/markdownReport";

interface ExportReportMenuProps {
  source: ExportReportSource;
  align?: "left" | "right";
}

export function ExportReportMenu({ source, align = "right" }: ExportReportMenuProps) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const copyTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const reduceMotion = useReducedMotion();

  useEffect(() => {
    const handleOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleEscape);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleEscape);
      if (copyTimerRef.current) clearTimeout(copyTimerRef.current);
    };
  }, []);

  const handleCopyForAi = async () => {
    const text = buildAiPromptExport(source);
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(text);
      } else {
        const area = document.createElement("textarea");
        area.value = text;
        area.style.position = "fixed";
        area.style.opacity = "0";
        document.body.appendChild(area);
        area.select();
        document.execCommand("copy");
        document.body.removeChild(area);
      }
      setCopied(true);
      if (copyTimerRef.current) clearTimeout(copyTimerRef.current);
      copyTimerRef.current = setTimeout(() => {
        setCopied(false);
        setOpen(false);
      }, 1500);
    } catch {
      setOpen(false);
    }
  };

  const handleDownloadMarkdown = () => {
    const md = buildValidationReportMarkdown(source);
    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `synthetixai-report-${source.validationId || "export"}.md`;
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    URL.revokeObjectURL(url);
    setOpen(false);
  };

  return (
    <div ref={containerRef} className="relative inline-block">
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
        className="tactile-btn inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border border-[var(--border-default)] bg-[var(--bg-elevated)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:border-[var(--border-strong)] hover:bg-[var(--bg-subtle)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent-primary)]"
      >
        <DocumentGeometricIcon className="h-3.5 w-3.5 text-[var(--accent-primary)]" />
        <span>Export Report</span>
        <ChevronGeometricIcon
          className={`h-3 w-3 text-[var(--text-secondary)] transition-transform duration-150 ${
            open ? "rotate-180" : ""
          }`}
        />
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            role="menu"
            aria-label="Export report options"
            initial={
              reduceMotion
                ? { opacity: 0 }
                : { opacity: 0, transform: "translateY(-4px) scale(0.97)" }
            }
            animate={{ opacity: 1, transform: "translateY(0px) scale(1)" }}
            exit={
              reduceMotion
                ? { opacity: 0 }
                : { opacity: 0, transform: "translateY(-4px) scale(0.97)" }
            }
            transition={{ duration: reduceMotion ? 0.1 : 0.14, ease: [0.23, 1, 0.32, 1] }}
            style={{
              transformOrigin: align === "right" ? "top right" : "top left",
              boxShadow: "var(--shadow-hero)",
            }}
            className={`absolute z-40 mt-1.5 w-64 rounded-md border border-[var(--border-default)] bg-[var(--bg-surface)] p-1 ${
              align === "right" ? "right-0" : "left-0"
            }`}
          >
            <button
              type="button"
              role="menuitem"
              onClick={handleCopyForAi}
              className="tactile-btn flex w-full items-start gap-2.5 rounded-sm px-2.5 py-2 text-left text-xs hover:bg-[var(--bg-elevated)] focus-visible:outline-2 focus-visible:outline-[var(--accent-primary)]"
            >
              {copied ? (
                <StatusDotIcon
                  filled
                  className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--status-unsolved-accent)]"
                />
              ) : (
                <CopyGeometricIcon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--accent-primary)]" />
              )}
              <div>
                <div className="font-semibold text-[var(--text-primary)]">
                  {copied ? "Copied for AI!" : "Copy for AI (Gemini / Claude / GPT)"}
                </div>
                <div className="text-[11px] text-[var(--text-secondary)]">
                  Markdown brief ready to paste
                </div>
              </div>
            </button>

            <button
              type="button"
              role="menuitem"
              onClick={handleDownloadMarkdown}
              className="tactile-btn flex w-full items-start gap-2.5 rounded-sm px-2.5 py-2 text-left text-xs hover:bg-[var(--bg-elevated)] focus-visible:outline-2 focus-visible:outline-[var(--accent-primary)]"
            >
              <DownloadGeometricIcon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--text-secondary)]" />
              <div>
                <div className="font-semibold text-[var(--text-primary)]">Download .md</div>
                <div className="text-[11px] text-[var(--text-secondary)]">
                  Save full structured Markdown file
                </div>
              </div>
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import {
  BrandMarkIcon,
  HistoryGeometricIcon,
  MoonGeometricIcon,
  PlusGeometricIcon,
  SunGeometricIcon,
} from "@/components/ui/Icons";

type ThemeMode = "light" | "dark";

const THEME_STORAGE_KEY = "synthetixai-theme";

interface TopHeaderProps {
  showNewValidation: boolean;
  onNewValidation: () => void;
  historyCount?: number;
  onOpenMobileHistory?: () => void;
}

export function TopHeader({
  showNewValidation,
  onNewValidation,
  historyCount = 0,
  onOpenMobileHistory,
}: TopHeaderProps) {
  const [theme, setTheme] = useState<ThemeMode>("light");

  useEffect(() => {
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
    const prefersDark =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-color-scheme: dark)").matches;
    const initial: ThemeMode =
      saved === "dark" || saved === "light" ? saved : prefersDark ? "dark" : "light";
    setTheme(initial);
    document.documentElement.dataset.theme = initial;
  }, []);

  const toggleTheme = () => {
    const next: ThemeMode = theme === "dark" ? "light" : "dark";
    setTheme(next);
    document.documentElement.dataset.theme = next;
    window.localStorage.setItem(THEME_STORAGE_KEY, next);
  };

  return (
    <header className="sticky top-0 z-30 border-b border-[var(--border-default)] bg-[var(--bg-surface)]">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        <div className="flex min-w-0 items-center gap-3">
          {onOpenMobileHistory && (
            <button
              type="button"
              onClick={onOpenMobileHistory}
              aria-label="Open validation history"
              className="tactile-btn inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border border-[var(--border-default)] bg-[var(--bg-elevated)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)] lg:hidden"
            >
              <HistoryGeometricIcon className="h-3.5 w-3.5" />
              {historyCount > 0 && <span className="font-mono tabular-nums">{historyCount}</span>}
            </button>
          )}

          <div
            aria-hidden="true"
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-sm border border-[var(--border-strong)] bg-[var(--bg-canvas)] text-[var(--accent-primary)]"
          >
            <BrandMarkIcon className="h-4.5 w-4.5" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2.5">
              <h1 className="truncate text-base font-semibold tracking-[-0.02em] text-[var(--text-primary)]">
                SynthetixAI
              </h1>
              <span className="hidden rounded-sm border border-[var(--border-default)] bg-[var(--bg-subtle)] px-2 py-0.5 font-mono text-[11px] font-medium text-[var(--text-secondary)] sm:inline-flex">
                5 Scouts · 3-Round Bench
              </span>
            </div>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {showNewValidation && (
            <Button variant="secondary" onClick={onNewValidation} className="px-3 py-1.5 text-xs">
              <PlusGeometricIcon className="h-3.5 w-3.5" />
              <span>New Validation</span>
            </Button>
          )}
          <Button
            variant="ghost"
            onClick={toggleTheme}
            aria-pressed={theme === "dark"}
            aria-label={theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"}
            className="border border-[var(--border-default)] px-2.5 py-1.5 text-xs"
          >
            {theme === "dark" ? (
              <>
                <SunGeometricIcon className="h-3.5 w-3.5 text-[var(--status-solved-accent)]" />
                <span className="hidden sm:inline">Light</span>
              </>
            ) : (
              <>
                <MoonGeometricIcon className="h-3.5 w-3.5 text-[var(--text-secondary)]" />
                <span className="hidden sm:inline">Dark</span>
              </>
            )}
          </Button>
        </div>
      </div>
    </header>
  );
}

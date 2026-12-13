import type { ValidationReport } from "@/lib/api/types";

export interface SavedValidationRun {
  id: string;
  savedAt: string;
  focusArea: string | null;
  report: ValidationReport;
}

const HISTORY_STORAGE_KEY = "synthetixai-validation-history";
const MAX_HISTORY_ITEMS = 25;

export function loadValidationHistory(): SavedValidationRun[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(HISTORY_STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(
      (entry): entry is SavedValidationRun =>
        typeof entry === "object" &&
        entry !== null &&
        typeof (entry as SavedValidationRun).id === "string" &&
        typeof (entry as SavedValidationRun).savedAt === "string" &&
        typeof (entry as SavedValidationRun).report === "object" &&
        (entry as SavedValidationRun).report !== null &&
        typeof (entry as SavedValidationRun).report.validationId === "string"
    );
  } catch {
    return [];
  }
}

export function persistValidationHistory(items: SavedValidationRun[]): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(
      HISTORY_STORAGE_KEY,
      JSON.stringify(items.slice(0, MAX_HISTORY_ITEMS))
    );
  } catch {
    // Ignore storage quota or private browsing errors gracefully
  }
}

export function upsertValidationHistory(
  current: SavedValidationRun[],
  report: ValidationReport,
  focusArea: string | null
): SavedValidationRun[] {
  const entry: SavedValidationRun = {
    id: report.validationId,
    savedAt: report.completedAt || report.createdAt || new Date().toISOString(),
    focusArea: focusArea?.trim() || null,
    report,
  };
  const deduped = current.filter((item) => item.id !== report.validationId);
  const next = [entry, ...deduped].slice(0, MAX_HISTORY_ITEMS);
  persistValidationHistory(next);
  return next;
}

export function removeValidationHistoryItem(
  current: SavedValidationRun[],
  id: string
): SavedValidationRun[] {
  const next = current.filter((item) => item.id !== id);
  persistValidationHistory(next);
  return next;
}

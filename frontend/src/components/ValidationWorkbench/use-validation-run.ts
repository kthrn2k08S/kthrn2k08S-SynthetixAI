"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { ScoutAgentLiveState } from "@/components/AgentStageCanvas/ScoutSvgStage";
import {
  ApiClientError,
  createValidation,
  getValidation,
  subscribeToValidationEvents,
} from "@/lib/api/client";
import type {
  DebateTurn,
  OpponentArgument,
  ProponentArgument,
  RetrievalSwarmResult,
  SourceDomain,
  ValidationProgressEvent,
  ValidationReport,
  ValidationRunStatus,
} from "@/lib/api/types";
import {
  loadValidationHistory,
  removeValidationHistoryItem,
  type SavedValidationRun,
  upsertValidationHistory,
} from "@/lib/history/validationHistory";

const ALL_DOMAINS: SourceDomain[] = [
  "GITHUB",
  "ACADEMIC",
  "GOOGLE_SCHOLAR",
  "PATENT",
  "MARKET_NEWS",
];

function createInitialAgents(): Record<SourceDomain, ScoutAgentLiveState> {
  return {
    GITHUB: { domain: "GITHUB", status: "PENDING" },
    ACADEMIC: { domain: "ACADEMIC", status: "PENDING" },
    GOOGLE_SCHOLAR: { domain: "GOOGLE_SCHOLAR", status: "PENDING" },
    PATENT: { domain: "PATENT", status: "PENDING" },
    MARKET_NEWS: { domain: "MARKET_NEWS", status: "PENDING" },
  };
}

function agentsFromRetrieval(
  retrievalSnapshot: RetrievalSwarmResult | null | undefined
): Record<SourceDomain, ScoutAgentLiveState> {
  const next = createInitialAgents();
  for (const a of retrievalSnapshot?.agents ?? []) {
    next[a.sourceDomain] = {
      domain: a.sourceDomain,
      status: a.status,
      queryUsed: a.queryUsed,
      matchCount: a.items.length,
      durationMs: a.durationMs,
      highlightTitle: a.items[0]?.title ?? null,
      errorMessage: a.errorMessage ?? null,
    };
  }
  return next;
}

export function useValidationRun() {
  const [problemStatement, setProblemStatement] = useState("");
  const [focusArea, setFocusArea] = useState("");
  const [activeFocusArea, setActiveFocusArea] = useState<string | null>(null);
  const [status, setStatus] = useState<ValidationRunStatus | null>(null);
  const [agents, setAgents] = useState<Record<SourceDomain, ScoutAgentLiveState>>(
    createInitialAgents
  );
  const [retrieval, setRetrieval] = useState<RetrievalSwarmResult | null>(null);
  const [proponent, setProponent] = useState<ProponentArgument | null>(null);
  const [opponent, setOpponent] = useState<OpponentArgument | null>(null);
  const [debateRounds, setDebateRounds] = useState<DebateTurn[]>([]);
  const [report, setReport] = useState<ValidationReport | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [history, setHistory] = useState<SavedValidationRun[]>([]);

  const cleanupRef = useRef<(() => void) | null>(null);
  const pollTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const submittedFocusRef = useRef<string | null>(null);

  const stopTracking = useCallback(() => {
    cleanupRef.current?.();
    cleanupRef.current = null;
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  useEffect(() => {
    setHistory(loadValidationHistory());
    return () => stopTracking();
  }, [stopTracking]);

  const applyReportSnapshot = useCallback((snapshot: ValidationReport) => {
    setStatus(snapshot.status);
    if (snapshot.retrieval) {
      setRetrieval(snapshot.retrieval);
      setAgents(agentsFromRetrieval(snapshot.retrieval));
    }
    if (snapshot.proponent) setProponent(snapshot.proponent);
    if (snapshot.opponent) setOpponent(snapshot.opponent);
    if (snapshot.rounds && snapshot.rounds.length > 0) {
      setDebateRounds(snapshot.rounds);
    }
    if (snapshot.status === "COMPLETED") {
      setReport(snapshot);
      setIsRunning(false);
      if (snapshot.verdict) {
        setHistory((prev) =>
          upsertValidationHistory(prev, snapshot, submittedFocusRef.current)
        );
      }
    } else if (snapshot.status === "FAILED") {
      setErrorMessage(snapshot.error?.message || "Validation could not be completed.");
      setIsRunning(false);
    }
  }, []);

  const startPollingFallback = useCallback(
    (validationId: string) => {
      if (pollTimerRef.current) return;
      pollTimerRef.current = setInterval(async () => {
        try {
          const snapshot = await getValidation(validationId, { page: 1, pageSize: 50 });
          applyReportSnapshot(snapshot);
          if (snapshot.status === "COMPLETED" || snapshot.status === "FAILED") {
            stopTracking();
          }
        } catch {
          // Keep polling quietly until terminal or user retries
        }
      }, 2000);
    },
    [applyReportSnapshot, stopTracking]
  );

  const handleEvent = useCallback(
    (event: ValidationProgressEvent) => {
      switch (event.type) {
        case "RUN_QUEUED":
          setStatus("QUEUED");
          break;
        case "SWARM_STARTED":
          setStatus("RETRIEVING");
          setAgents((prev) => {
            const next = { ...prev };
            for (const d of ALL_DOMAINS) next[d] = { domain: d, status: "RUNNING" };
            return next;
          });
          break;
        case "AGENT_STARTED":
          setStatus("RETRIEVING");
          setAgents((prev) => ({
            ...prev,
            [event.domain]: {
              domain: event.domain,
              status: "RUNNING",
              queryUsed: event.queryUsed,
            },
          }));
          break;
        case "AGENT_COMPLETED":
          setAgents((prev) => ({
            ...prev,
            [event.domain]: {
              ...prev[event.domain],
              domain: event.domain,
              status: event.status,
              matchCount: event.matchCount,
              durationMs: event.durationMs,
              highlightTitle: event.highlightTitle,
              errorMessage: event.errorMessage,
            },
          }));
          break;
        case "DEBATE_STAGE_STARTED":
          setStatus(`DEBATING_${event.stage}` as ValidationRunStatus);
          break;
        case "DEBATE_PROPONENT_COMPLETED":
          setProponent(event.argument);
          break;
        case "DEBATE_OPPONENT_COMPLETED":
          setOpponent(event.argument);
          break;
        case "DEBATE_TURN_COMPLETED":
          setDebateRounds((prev) => {
            const exists = prev.some((t) => t.turnId === event.turn.turnId);
            if (exists) {
              return prev.map((t) => (t.turnId === event.turn.turnId ? event.turn : t));
            }
            return [...prev, event.turn];
          });
          break;
        case "VALIDATION_COMPLETED":
          applyReportSnapshot(event.report);
          stopTracking();
          break;
        case "VALIDATION_FAILED":
          setStatus("FAILED");
          setErrorMessage(event.error.message);
          setIsRunning(false);
          stopTracking();
          break;
      }
    },
    [applyReportSnapshot, stopTracking]
  );

  const submitValidation = useCallback(async () => {
    stopTracking();
    const cleanedFocus = focusArea.trim() || null;
    submittedFocusRef.current = cleanedFocus;
    setActiveFocusArea(cleanedFocus);
    setErrorMessage(null);
    setReport(null);
    setRetrieval(null);
    setProponent(null);
    setOpponent(null);
    setDebateRounds([]);
    setAgents(createInitialAgents());
    setStatus("QUEUED");
    setIsRunning(true);

    const idempotencyKey =
      typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
        ? crypto.randomUUID()
        : `run-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;

    try {
      const accepted = await createValidation(
        {
          problemStatement: problemStatement.trim(),
          focusArea: cleanedFocus,
        },
        idempotencyKey
      );
      cleanupRef.current = subscribeToValidationEvents(
        accepted.eventsUrl,
        handleEvent,
        () => startPollingFallback(accepted.validationId)
      );
    } catch (err) {
      setStatus("FAILED");
      setIsRunning(false);
      if (err instanceof ApiClientError) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage("Unable to reach the validation service. Please try again.");
      }
    }
  }, [focusArea, handleEvent, problemStatement, startPollingFallback, stopTracking]);

  const resetValidation = useCallback(() => {
    stopTracking();
    submittedFocusRef.current = null;
    setActiveFocusArea(null);
    setErrorMessage(null);
    setReport(null);
    setRetrieval(null);
    setProponent(null);
    setOpponent(null);
    setDebateRounds([]);
    setAgents(createInitialAgents());
    setStatus(null);
    setIsRunning(false);
    setProblemStatement("");
    setFocusArea("");
  }, [stopTracking]);

  const restoreValidation = useCallback(
    (saved: SavedValidationRun) => {
      stopTracking();
      const restoredFocus = saved.focusArea?.trim() || null;
      submittedFocusRef.current = restoredFocus;
      setActiveFocusArea(restoredFocus);
      setProblemStatement(saved.report.problemStatement);
      setFocusArea(restoredFocus ?? "");
      setErrorMessage(null);
      setIsRunning(false);
      setStatus(saved.report.status);
      setRetrieval(saved.report.retrieval ?? null);
      setAgents(agentsFromRetrieval(saved.report.retrieval));
      setProponent(saved.report.proponent ?? null);
      setOpponent(saved.report.opponent ?? null);
      setDebateRounds(saved.report.rounds ?? []);
      setReport(saved.report);
    },
    [stopTracking]
  );

  const deleteHistoryItem = useCallback((id: string) => {
    setHistory((prev) => removeValidationHistoryItem(prev, id));
  }, []);

  return {
    problemStatement,
    setProblemStatement,
    focusArea,
    setFocusArea,
    activeFocusArea,
    status,
    agents,
    retrieval,
    proponent,
    opponent,
    debateRounds,
    report,
    errorMessage,
    isRunning,
    history,
    submitValidation,
    resetValidation,
    restoreValidation,
    deleteHistoryItem,
  };
}

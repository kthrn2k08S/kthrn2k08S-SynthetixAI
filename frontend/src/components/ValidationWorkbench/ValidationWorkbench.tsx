"use client";

import { useState } from "react";
import { AgentStageCanvas } from "@/components/AgentStageCanvas/AgentStageCanvas";
import { DebatePanel } from "@/components/DebatePanel/DebatePanel";
import { HistorySidebar } from "@/components/HistorySidebar/HistorySidebar";
import { IdeaInputForm } from "@/components/IdeaInputForm/IdeaInputForm";
import { PipelineStatusBar } from "@/components/PipelineStatusBar/PipelineStatusBar";
import { PriorArtList } from "@/components/PriorArtList/PriorArtList";
import { RecommendationsPanel } from "@/components/RecommendationsPanel/RecommendationsPanel";
import { TopHeader } from "@/components/TopHeader/TopHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { AlertGeometricIcon } from "@/components/ui/Icons";
import { VerdictSummaryPanel } from "@/components/VerdictSummaryPanel/VerdictSummaryPanel";
import { useValidationRun } from "./use-validation-run";

export function ValidationWorkbench() {
  const [desktopSidebarCollapsed, setDesktopSidebarCollapsed] = useState(false);
  const [mobileHistoryOpen, setMobileHistoryOpen] = useState(false);

  const {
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
  } = useValidationRun();

  const completedAgents = Object.values(agents).filter((a) =>
    ["SUCCEEDED", "EMPTY", "FAILED", "TIMED_OUT"].includes(a.status)
  ).length;

  const activeRetrieval = report?.retrieval ?? retrieval;
  const activeProponent = report?.proponent ?? proponent;
  const activeOpponent = report?.opponent ?? opponent;
  const activeRounds = report?.rounds?.length ? report.rounds : debateRounds;
  const verdict = report?.verdict ?? null;

  const handleNewValidation = () => {
    resetValidation();
    document.getElementById("problem-statement")?.focus();
  };

  return (
    <div className="min-h-svh overflow-x-hidden bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      <TopHeader
        showNewValidation={Boolean(status || errorMessage || problemStatement.trim())}
        onNewValidation={handleNewValidation}
        historyCount={history.length}
        onOpenMobileHistory={() => setMobileHistoryOpen(true)}
      />

      <div className="flex flex-col lg:flex-row">
        <HistorySidebar
          history={history}
          activeValidationId={report?.validationId ?? null}
          desktopCollapsed={desktopSidebarCollapsed}
          mobileOpen={mobileHistoryOpen}
          onToggleDesktopCollapse={() => setDesktopSidebarCollapsed((prev) => !prev)}
          onCloseMobile={() => setMobileHistoryOpen(false)}
          onNewValidation={handleNewValidation}
          onSelectHistory={restoreValidation}
          onDeleteHistory={deleteHistoryItem}
        />

        <main className="mx-auto min-w-0 w-full max-w-7xl flex-1 space-y-6 px-4 py-6 sm:px-6 lg:px-8">
          <IdeaInputForm
            problemStatement={problemStatement}
            focusArea={focusArea}
            isSubmitting={isRunning}
            onProblemChange={setProblemStatement}
            onFocusAreaChange={setFocusArea}
            onSubmit={submitValidation}
          />

          {status && (
            <div className="space-y-4">
              <PipelineStatusBar
                status={status}
                completedAgents={completedAgents}
                failedDomains={activeRetrieval?.failedDomains}
                agents={agents}
              />
              <AgentStageCanvas
                status={status}
                agents={agents}
                proponent={activeProponent}
                opponent={activeOpponent}
              />
            </div>
          )}

          {errorMessage && (
            <div
              role="alert"
              className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-[var(--status-error-border)] bg-[var(--status-error-bg)] px-4 py-3 text-sm text-[var(--status-error-text)]"
            >
              <div className="flex items-center gap-2">
                <AlertGeometricIcon className="h-4 w-4 shrink-0" />
                <span>{errorMessage}</span>
              </div>
              <Button variant="secondary" onClick={submitValidation}>
                Retry Validation
              </Button>
            </div>
          )}

          {isRunning && !verdict && (
            <div
              role="status"
              aria-busy="true"
              aria-label="Generating validation report"
              className="grid grid-cols-1 gap-6 lg:grid-cols-12"
            >
              <Card className="lg:col-span-5">
                <CardBody className="space-y-3">
                  <div className="h-4 w-36 animate-pulse rounded-sm bg-[var(--bg-subtle)]" />
                  <div className="h-5 w-48 animate-pulse rounded-sm bg-[var(--bg-subtle)]" />
                  <div className="h-24 w-full animate-pulse rounded-sm bg-[var(--bg-subtle)]" />
                </CardBody>
              </Card>
              <Card className="lg:col-span-7">
                <CardBody className="space-y-3">
                  <div className="h-4 w-44 animate-pulse rounded-sm bg-[var(--bg-subtle)]" />
                  <div className="h-5 w-2/3 animate-pulse rounded-sm bg-[var(--bg-subtle)]" />
                  <div className="h-24 w-full animate-pulse rounded-sm bg-[var(--bg-subtle)]" />
                </CardBody>
              </Card>
            </div>
          )}

          {!status && !errorMessage && (
            <Card>
              <CardBody className="py-7 text-center">
                <p className="text-sm font-medium text-[var(--text-primary)]">
                  Ready to validate your problem statement
                </p>
                <p className="mx-auto mt-1 max-w-xl text-xs text-[var(--text-secondary)]">
                  Submit a problem statement above to run 5 parallel retrieval scouts (GitHub,
                  Academic, Google Scholar, Patent, Market/News) and a 3-round courtroom debate.
                </p>
              </CardBody>
            </Card>
          )}

          {verdict && report && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-start">
              <div className="space-y-6 lg:col-span-5">
                <VerdictSummaryPanel
                  verdict={verdict}
                  report={report}
                  focusArea={activeFocusArea}
                />
                <DebatePanel
                  proponent={activeProponent}
                  opponent={activeOpponent}
                  verdict={verdict}
                  rounds={activeRounds}
                  report={report}
                  focusArea={activeFocusArea}
                />
              </div>

              <div className="space-y-6 lg:col-span-7">
                <RecommendationsPanel
                  validationId={report.validationId}
                  recommendations={verdict.recommendations}
                />
                <PriorArtList items={verdict.matchedItems} />
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

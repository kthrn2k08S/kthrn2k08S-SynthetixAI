"use client";

import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { Card, CardBody } from "@/components/ui/Card";
import type {
  OpponentArgument,
  ProponentArgument,
  SourceDomain,
  ValidationRunStatus,
} from "@/lib/api/types";
import { DebateSvgStage, type DebateStageSpeaker } from "./DebateSvgStage";
import { ScoutSvgStage, type ScoutAgentLiveState } from "./ScoutSvgStage";

interface AgentStageCanvasProps {
  status: ValidationRunStatus;
  agents: Record<SourceDomain, ScoutAgentLiveState>;
  proponent: ProponentArgument | null;
  opponent: OpponentArgument | null;
}

function getDebateSpeaker(status: ValidationRunStatus): DebateStageSpeaker {
  if (status === "DEBATING_OPPONENT") return "OPPONENT";
  if (status === "DEBATING_JUDGE" || status === "COMPLETED") return "JUDGE";
  return "PROPONENT";
}

export function AgentStageCanvas({
  status,
  agents,
  proponent,
  opponent,
}: AgentStageCanvasProps) {
  const reduceMotion = useReducedMotion();
  const isRetrievalPhase = status === "QUEUED" || status === "RETRIEVING";
  const stageKey = isRetrievalPhase ? "stage-retrieval" : "stage-debate";

  return (
    <Card>
      <CardBody className="min-h-[210px]">
        <AnimatePresence mode="wait">
          {isRetrievalPhase ? (
            <motion.div
              key={stageKey}
              initial={
                reduceMotion
                  ? { opacity: 0 }
                  : { opacity: 0, transform: "translateY(4px) scale(0.985)" }
              }
              animate={{ opacity: 1, transform: "translateY(0px) scale(1)" }}
              exit={
                reduceMotion
                  ? { opacity: 0 }
                  : { opacity: 0, transform: "translateY(-4px) scale(0.985)" }
              }
              transition={{ duration: reduceMotion ? 0.12 : 0.2, ease: [0.23, 1, 0.32, 1] }}
            >
              <ScoutSvgStage agents={agents} />
            </motion.div>
          ) : (
            <motion.div
              key={stageKey}
              initial={
                reduceMotion
                  ? { opacity: 0 }
                  : { opacity: 0, transform: "translateY(4px) scale(0.985)" }
              }
              animate={{ opacity: 1, transform: "translateY(0px) scale(1)" }}
              exit={
                reduceMotion
                  ? { opacity: 0 }
                  : { opacity: 0, transform: "translateY(-4px) scale(0.985)" }
              }
              transition={{ duration: reduceMotion ? 0.12 : 0.22, ease: [0.23, 1, 0.32, 1] }}
            >
              <DebateSvgStage
                activeStage={getDebateSpeaker(status)}
                proponent={proponent}
                opponent={opponent}
                isCompleted={status === "COMPLETED"}
              />
            </motion.div>
          )}
        </AnimatePresence>
      </CardBody>
    </Card>
  );
}

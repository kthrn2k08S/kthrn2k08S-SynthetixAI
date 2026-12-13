export type ValidationId = string & { readonly __brand: "ValidationId" };
export type EvidenceId = string & { readonly __brand: "EvidenceId" };

export type SourceDomain =
  | "GITHUB"
  | "ACADEMIC"
  | "GOOGLE_SCHOLAR"
  | "PATENT"
  | "MARKET_NEWS";

export type AgentExecutionStatus =
  | "PENDING"
  | "RUNNING"
  | "SUCCEEDED"
  | "EMPTY"
  | "FAILED"
  | "TIMED_OUT";

export type VerdictClassification = "ALREADY_SOLVED" | "UNSOLVED";

export type ValidationRunStatus =
  | "QUEUED"
  | "RETRIEVING"
  | "DEBATING_PROPONENT"
  | "DEBATING_OPPONENT"
  | "DEBATING_JUDGE"
  | "COMPLETED"
  | "FAILED";

export interface CreateValidationInput {
  problemStatement: string;
  focusArea?: string | null;
}

export interface ValidationAccepted {
  validationId: ValidationId;
  status: ValidationRunStatus;
  eventsUrl: string;
  resultUrl: string;
}

export interface RetrievedEvidenceItem {
  evidenceId: EvidenceId;
  title: string;
  sourceDomain: SourceDomain;
  canonicalUrl: string;
  canonicalIdentifier: string;
  summary: string;
  similarityScore: number;
  publishedOrUpdatedAt?: string | null;
  metadata?: Record<string, string | number | boolean>;
}

export interface AgentRetrievalSummary {
  sourceDomain: SourceDomain;
  status: AgentExecutionStatus;
  queryUsed: string;
  items: RetrievedEvidenceItem[];
  durationMs: number;
  errorMessage?: string | null;
}

export interface RetrievalSwarmResult {
  agents: AgentRetrievalSummary[];
  aggregatedItems: RetrievedEvidenceItem[];
  hasPartialFailures: boolean;
  failedDomains: SourceDomain[];
  totalDurationMs: number;
}

export interface ProponentArgument {
  role: "PROPONENT";
  thesis: string;
  supportingPoints: string[];
  feasibilityHighlights: string[];
  citedEvidenceIds: EvidenceId[];
}

export interface OpponentArgument {
  role: "OPPONENT";
  thesis: string;
  flawsAndRisks: string[];
  saturationSignals: string[];
  duplicateProjects: string[];
  rebuttalToProponent: string;
  citedEvidenceIds: EvidenceId[];
}

export interface MatchedPriorArt {
  evidenceId: EvidenceId;
  title: string;
  sourceDomain: SourceDomain;
  canonicalUrl: string;
  canonicalIdentifier: string;
  summary: string;
  similarityScore: number;
  overlapReason: string;
}

export interface ActionableRecommendation {
  rank: number;
  title: string;
  action: string;
  differentiationImpact: string;
}

export interface ValidationVerdict {
  role: "JUDGE";
  overallSimilarityPercentage: number;
  viabilityNoveltyRating: number;
  verdict: VerdictClassification;
  verdictRationale: string;
  matchedItems: MatchedPriorArt[];
  recommendations: ActionableRecommendation[];
  judgeSynthesis: string;
}

export interface PaginationMeta {
  page: number;
  pageSize: number;
  totalItems: number;
  totalPages: number;
}

export interface APIErrorDetail {
  code: string;
  message: string;
  details?: Record<string, unknown> | null;
  requestId?: string | null;
}

export interface APIErrorResponse {
  error: APIErrorDetail;
}

export type DebateSpeakerRole = "PROPONENT" | "OPPONENT" | "JUDGE";
export type DebateReplyTarget = "PROPONENT" | "OPPONENT" | "JUDGE" | "BOTH";
export type DebateRoundKind = "OPENING" | "INTERVENTION" | "REBUTTAL" | "RULING" | "CLOSING";

export interface DebateTurn {
  turnId: string;
  roundNumber: number;
  roundKind: DebateRoundKind;
  roundLabel: string;
  speaker: DebateSpeakerRole;
  replyingTo?: DebateReplyTarget | null;
  headline: string;
  summary: string;
  points: string[];
  citedEvidenceIds: string[];
  hasNewEvidence?: boolean | null;
}

export interface ValidationReport {
  validationId: ValidationId;
  problemStatement: string;
  status: ValidationRunStatus;
  createdAt: string;
  completedAt?: string | null;
  retrieval?: RetrievalSwarmResult | null;
  proponent?: ProponentArgument | null;
  opponent?: OpponentArgument | null;
  verdict?: ValidationVerdict | null;
  rounds?: DebateTurn[];
  matchedItemsPagination?: PaginationMeta | null;
  error?: APIErrorDetail | null;
}

export type ValidationProgressEvent =
  | { type: "RUN_QUEUED"; validationId: ValidationId }
  | { type: "SWARM_STARTED"; domains: SourceDomain[] }
  | { type: "AGENT_STARTED"; domain: SourceDomain; queryUsed: string }
  | {
      type: "AGENT_COMPLETED";
      domain: SourceDomain;
      status: AgentExecutionStatus;
      matchCount: number;
      durationMs: number;
      highlightTitle?: string | null;
      errorMessage?: string | null;
    }
  | { type: "DEBATE_STAGE_STARTED"; stage: "PROPONENT" | "OPPONENT" | "JUDGE" }
  | { type: "DEBATE_PROPONENT_COMPLETED"; argument: ProponentArgument }
  | { type: "DEBATE_OPPONENT_COMPLETED"; argument: OpponentArgument }
  | { type: "DEBATE_TURN_COMPLETED"; turn: DebateTurn }
  | { type: "VALIDATION_COMPLETED"; report: ValidationReport }
  | { type: "VALIDATION_FAILED"; error: APIErrorDetail };

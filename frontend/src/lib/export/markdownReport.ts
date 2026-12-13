import { isSafeHttpUrl } from "@/lib/api/client";
import type {
  DebateTurn,
  OpponentArgument,
  ProponentArgument,
  ValidationReport,
  ValidationVerdict,
} from "@/lib/api/types";

export interface ExportReportSource {
  validationId?: string;
  problemStatement?: string;
  focusArea?: string | null;
  createdAt?: string;
  completedAt?: string | null;
  proponent?: ProponentArgument | null;
  opponent?: OpponentArgument | null;
  rounds?: DebateTurn[];
  verdict: ValidationVerdict;
}

export function fromValidationReport(
  report: ValidationReport,
  focusArea?: string | null
): ExportReportSource | null {
  if (!report.verdict) return null;
  return {
    validationId: report.validationId,
    problemStatement: report.problemStatement,
    focusArea: focusArea ?? null,
    createdAt: report.createdAt,
    completedAt: report.completedAt ?? null,
    proponent: report.proponent ?? null,
    opponent: report.opponent ?? null,
    rounds: report.rounds ?? [],
    verdict: report.verdict,
  };
}

export function buildValidationReportMarkdown(source: ExportReportSource): string {
  const { verdict, proponent, opponent, rounds } = source;
  const isSolved = verdict.verdict === "ALREADY_SOLVED";
  const isSaturated =
    isSolved &&
    (verdict.overallSimilarityPercentage >= 80 || verdict.viabilityNoveltyRating <= 3);
  const verdictLabel = !isSolved
    ? "Unsolved Opportunity"
    : isSaturated
      ? "Already Solved (Saturated)"
      : "Already Solved";

  const sortedRecs = [...verdict.recommendations].sort((a, b) => a.rank - b.rank);
  const sortedMatches = [...verdict.matchedItems].sort(
    (a, b) => b.similarityScore - a.similarityScore
  );

  const lines: string[] = [
    "# SynthetixAI Validation Report",
    "",
    `- **Validation ID:** \`${source.validationId || "local-export"}\``,
    `- **Track / Focus Area:** ${source.focusArea?.trim() || "General"}`,
    `- **Generated:** ${source.completedAt || source.createdAt || new Date().toISOString()}`,
    "",
    "## Problem Statement",
    "",
    source.problemStatement?.trim() || "Problem statement not provided.",
    "",
    "## Verdict & Scores",
    "",
    `- **Verdict:** ${verdictLabel}`,
    `- **Overall Similarity:** ${verdict.overallSimilarityPercentage}%`,
    `- **Viability / Novelty Rating:** ${verdict.viabilityNoveltyRating} / 10`,
    "",
    `**Rationale:** ${verdict.verdictRationale}`,
    "",
    "## Adversarial Debate Trio Summary",
    "",
    "### 1. Proponent (Feasibility Advocate)",
    proponent ? `- **Thesis:** ${proponent.thesis}` : "- Not available.",
    ...(proponent
      ? proponent.supportingPoints.map((pt) => `- **Strength:** ${pt}`)
      : []),
    "",
    "### 2. Opponent (Adversarial Critic)",
    opponent ? `- **Thesis:** ${opponent.thesis}` : "- Not available.",
    ...(opponent
      ? [
          `- **Direct Rebuttal:** ${opponent.rebuttalToProponent}`,
          ...opponent.flawsAndRisks.map((flaw) => `- **Risk / Flaw:** ${flaw}`),
        ]
      : []),
    "",
    "### 3. Judge Synthesis",
    verdict.judgeSynthesis,
    "",
  ];

  if (rounds && rounds.length > 0) {
    lines.push("## Courtroom Debate Transcript", "");
    for (const turn of rounds) {
      const replySuffix = turn.replyingTo ? ` (Replying to ${turn.replyingTo})` : "";
      lines.push(`### ${turn.roundLabel} · ${turn.speaker}${replySuffix}`);
      lines.push(`- **Headline:** ${turn.headline}`);
      lines.push(`- **Summary:** ${turn.summary}`);
      for (const point of turn.points) {
        lines.push(`  - ${point}`);
      }
      lines.push("");
    }
  }

  lines.push(`## Top ${sortedRecs.length} Ranked Actionable Recommendations`, "");
  lines.push(
    ...sortedRecs.flatMap((rec) => [
      `${rec.rank}. **${rec.title}**`,
      `   - **Action:** ${rec.action}`,
      `   - **Differentiation Impact:** ${rec.differentiationImpact}`,
    ])
  );
  lines.push("", "## Matched Prior Art & Existing Solutions", "");

  if (sortedMatches.length === 0) {
    lines.push("No direct prior-art items recorded.");
  } else {
    for (const item of sortedMatches) {
      const safeTitle = isSafeHttpUrl(item.canonicalUrl)
        ? `[${item.title}](${item.canonicalUrl.trim()})`
        : item.title;
      lines.push(
        `- **${safeTitle}** (${item.sourceDomain} · \`${item.canonicalIdentifier}\` · ${item.similarityScore}% topic overlap)`
      );
      lines.push(`  - ${item.overlapReason}`);
    }
  }

  return lines.join("\n");
}

export function buildAiPromptExport(source: ExportReportSource): string {
  const md = buildValidationReportMarkdown(source);
  return [
    "Review the following SynthetixAI prior-art validation report. Help me refine the strongest technical architecture, validate assumptions, and execute the top differentiation pivot.",
    "",
    md,
  ].join("\n");
}

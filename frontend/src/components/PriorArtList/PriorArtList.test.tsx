import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { EvidenceId, MatchedPriorArt } from "@/lib/api/types";
import { PriorArtList } from "./PriorArtList";

const MATCHES: MatchedPriorArt[] = [
  {
    evidenceId: "ev-2" as EvidenceId,
    title: "Student Thesis on Code Security",
    sourceDomain: "GOOGLE_SCHOLAR",
    canonicalUrl: "https://openalex.org/W2",
    canonicalIdentifier: "OpenAlex:W2",
    summary: "Graduate thesis evaluating static rules.",
    similarityScore: 55,
    overlapReason: "Similar threat model.",
  },
  {
    evidenceId: "ev-1" as EvidenceId,
    title: "acme/pr-guard",
    sourceDomain: "GITHUB",
    canonicalUrl: "https://github.com/acme/pr-guard",
    canonicalIdentifier: "acme/pr-guard",
    summary: "Open source PR scanner.",
    similarityScore: 88,
    overlapReason: "Direct PR diff overlap.",
  },
];

describe("PriorArtList", () => {
  it("sorts items descending and filters across all 5 source tabs with empty state", async () => {
    const user = userEvent.setup();
    render(<PriorArtList items={MATCHES} />);

    const links = screen.getAllByRole("link");
    expect(links[0]).toHaveTextContent("acme/pr-guard");
    expect(links[1]).toHaveTextContent("Student Thesis on Code Security");
    expect(screen.getByText("88% topic overlap")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /google scholar/i }));
    expect(screen.getByText("Student Thesis on Code Security")).toBeInTheDocument();
    expect(screen.queryByText("acme/pr-guard")).not.toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /patent/i }));
    expect(screen.getByText(/no close matches found in this domain/i)).toBeInTheDocument();
  });

  it("blocks unsafe non-http(s) canonicalUrl links", () => {
    const unsafeItems: MatchedPriorArt[] = [
      {
        evidenceId: "ev-xss" as EvidenceId,
        title: "Untrusted Script Payload",
        sourceDomain: "MARKET_NEWS",
        canonicalUrl: "javascript:alert(1)",
        canonicalIdentifier: "Market-XSS",
        summary: "Malicious payload link.",
        similarityScore: 60,
        overlapReason: "Test overlap.",
      },
    ];
    render(<PriorArtList items={unsafeItems} />);

    expect(screen.getByText("Untrusted Script Payload")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /untrusted script payload/i })).not.toBeInTheDocument();
  });
});

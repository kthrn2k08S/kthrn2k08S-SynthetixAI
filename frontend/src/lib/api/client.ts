import type {
  APIErrorDetail,
  APIErrorResponse,
  CreateValidationInput,
  SourceDomain,
  ValidationAccepted,
  ValidationProgressEvent,
  ValidationReport,
} from "./types";

const DEFAULT_API_BASE_URL = "http://localhost:8000";

export function isSafeHttpUrl(url: string | null | undefined): url is string {
  return typeof url === "string" && /^https?:\/\//i.test(url.trim());
}

export function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  return (configured || DEFAULT_API_BASE_URL).replace(/\/+$/, "");
}

export class ApiClientError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(detail: APIErrorDetail, status: number) {
    super(detail.message);
    this.name = "ApiClientError";
    this.code = detail.code;
    this.status = status;
  }
}

function isApiErrorResponse(value: unknown): value is APIErrorResponse {
  return (
    typeof value === "object" &&
    value !== null &&
    "error" in value &&
    typeof (value as APIErrorResponse).error?.message === "string"
  );
}

function assertValidationAccepted(value: unknown): ValidationAccepted {
  if (
    typeof value !== "object" ||
    value === null ||
    typeof (value as ValidationAccepted).validationId !== "string" ||
    typeof (value as ValidationAccepted).eventsUrl !== "string"
  ) {
    throw new Error("Malformed validation accepted payload from server.");
  }
  return value as ValidationAccepted;
}

function sanitizeCanonicalUrl(url: unknown): string {
  return typeof url === "string" && isSafeHttpUrl(url) ? url.trim() : "";
}

function assertValidationReport(value: unknown): ValidationReport {
  if (
    typeof value !== "object" ||
    value === null ||
    typeof (value as ValidationReport).validationId !== "string" ||
    typeof (value as ValidationReport).status !== "string"
  ) {
    throw new Error("Malformed validation report payload from server.");
  }
  const report = value as ValidationReport;
  if (report.verdict?.matchedItems) {
    report.verdict.matchedItems = report.verdict.matchedItems.map((item) => ({
      ...item,
      canonicalUrl: sanitizeCanonicalUrl(item.canonicalUrl),
    }));
  }
  if (report.retrieval?.agents) {
    report.retrieval.agents = report.retrieval.agents.map((agent) => ({
      ...agent,
      items: agent.items.map((item) => ({
        ...item,
        canonicalUrl: sanitizeCanonicalUrl(item.canonicalUrl),
      })),
    }));
  }
  return report;
}

export async function createValidation(
  input: CreateValidationInput,
  idempotencyKey: string
): Promise<ValidationAccepted> {
  const response = await fetch(`${getApiBaseUrl()}/api/v1/validations`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": idempotencyKey,
    },
    body: JSON.stringify(input),
  });

  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    if (isApiErrorResponse(data)) {
      throw new ApiClientError(data.error, response.status);
    }
    throw new ApiClientError(
      { code: `HTTP_${response.status}`, message: "Failed to start validation." },
      response.status
    );
  }
  return assertValidationAccepted(data);
}

export async function getValidation(
  validationId: string,
  options?: { page?: number; pageSize?: number; domain?: SourceDomain }
): Promise<ValidationReport> {
  const params = new URLSearchParams();
  if (options?.page) params.set("page", String(options.page));
  if (options?.pageSize) params.set("pageSize", String(options.pageSize));
  if (options?.domain) params.set("domain", options.domain);
  const query = params.toString();
  const url = `${getApiBaseUrl()}/api/v1/validations/${encodeURIComponent(validationId)}${
    query ? `?${query}` : ""
  }`;

  const response = await fetch(url, { cache: "no-store" });
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    if (isApiErrorResponse(data)) {
      throw new ApiClientError(data.error, response.status);
    }
    throw new ApiClientError(
      { code: `HTTP_${response.status}`, message: "Failed to load validation report." },
      response.status
    );
  }
  return assertValidationReport(data);
}

export function subscribeToValidationEvents(
  eventsPath: string,
  onEvent: (event: ValidationProgressEvent) => void,
  onDisconnect: () => void
): () => void {
  const absoluteUrl = eventsPath.startsWith("http")
    ? eventsPath
    : `${getApiBaseUrl()}${eventsPath}`;
  const source = new EventSource(absoluteUrl);
  let closed = false;

  source.onmessage = (message) => {
    try {
      const parsed = JSON.parse(message.data) as ValidationProgressEvent;
      if (parsed && typeof parsed.type === "string") {
        onEvent(parsed);
        if (parsed.type === "VALIDATION_COMPLETED" || parsed.type === "VALIDATION_FAILED") {
          closed = true;
          source.close();
        }
      }
    } catch {
      // Ignore malformed keepalive/event frames
    }
  };

  source.onerror = () => {
    if (!closed) {
      closed = true;
      source.close();
      onDisconnect();
    }
  };

  return () => {
    if (!closed) {
      closed = true;
      source.close();
    }
  };
}

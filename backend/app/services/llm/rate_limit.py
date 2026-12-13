"""Rate-limit (429) detection, Retry-After parsing, and exponential backoff helpers."""

import random

from app.core.errors import RateLimitExceededError

_RATE_LIMIT_TOKENS = (
    "429",
    "resource_exhausted",
    "rate limit",
    "rate_limit",
    "too many requests",
    "quota exceeded",
)


def is_rate_limit_error(exc: BaseException) -> bool:
    """Return True if an upstream SDK or HTTP exception indicates HTTP 429 / quota limit."""
    if isinstance(exc, RateLimitExceededError):
        return True
    status_code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if status_code == 429:
        return True
    response = getattr(exc, "response", None)
    if getattr(response, "status_code", None) == 429:
        return True
    status_text = getattr(exc, "status", None)
    if isinstance(status_text, str) and status_text.upper() == "RESOURCE_EXHAUSTED":
        return True
    message = str(exc).lower()
    return any(token in message for token in _RATE_LIMIT_TOKENS)


def extract_retry_after_seconds(exc: BaseException, *, _depth: int = 0) -> float | None:
    """Extract numeric Retry-After seconds from exception attributes, headers, or __cause__."""
    if _depth > 4:
        return None
    direct = getattr(exc, "retry_after", None)
    if isinstance(direct, int | float) and direct > 0:
        return min(120.0, float(direct))

    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None)
    if headers is not None and hasattr(headers, "get"):
        raw = headers.get("retry-after") or headers.get("Retry-After")
        if raw is not None:
            try:
                parsed = float(str(raw).strip())
                if parsed > 0:
                    return min(120.0, max(0.1, parsed))
            except ValueError:
                pass

    cause = exc.__cause__
    if cause is not None and cause is not exc:
        return extract_retry_after_seconds(cause, _depth=_depth + 1)
    return None


def compute_backoff_delay(
    attempt: int,
    *,
    base_delay: float = 5.0,
    max_delay: float = 20.0,
    retry_after: float | None = None,
) -> float:
    """Compute Retry-After-aware exponential backoff with equal jitter (50%..100% of cap)."""
    if retry_after is not None and retry_after > 0:
        return min(120.0, retry_after)
    capped = min(max_delay, base_delay * (2**attempt))
    return capped * random.uniform(0.5, 1.0)

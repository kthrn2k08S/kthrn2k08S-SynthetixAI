"""Resilient LLM orchestrator with Semaphore(1), immediate fallback, and 429 backoff."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol, TypeVar
from weakref import WeakKeyDictionary

from pydantic import BaseModel

from app.core.errors import RateLimitExceededError, UpstreamProviderError
from app.services.llm.rate_limit import (
    compute_backoff_delay,
    extract_retry_after_seconds,
    is_rate_limit_error,
)

logger = logging.getLogger(__name__)

TModel = TypeVar("TModel", bound=BaseModel)

_LOOP_SEMAPHORES: WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Semaphore] = (
    WeakKeyDictionary()
)


def get_loop_semaphore() -> asyncio.Semaphore:
    """Return a shared asyncio.Semaphore(1) bound to the active running event loop."""
    loop = asyncio.get_running_loop()
    sem = _LOOP_SEMAPHORES.get(loop)
    if sem is None:
        sem = asyncio.Semaphore(1)
        _LOOP_SEMAPHORES[loop] = sem
    return sem


class _StructuredCaller(Protocol):
    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[TModel],
    ) -> TModel: ...


@dataclass(frozen=True)
class ModelCandidate:
    """A named LLM client entry inside an ordered fallback chain."""

    name: str
    client: _StructuredCaller


class ResilientLLMClient:
    """Wraps primary/fallback LLM candidates with concurrency guard and 429/connection fallback."""

    def __init__(
        self,
        *,
        default_chain: list[ModelCandidate],
        role_chains: dict[str, list[ModelCandidate]] | None = None,
        semaphore: asyncio.Semaphore | None = None,
        max_retries: int = 3,
        base_delay: float = 5.0,
        max_delay: float = 20.0,
        sleep_fn: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        if not default_chain:
            raise ValueError("ResilientLLMClient requires at least one ModelCandidate.")
        self._default_chain = default_chain
        self._role_chains = role_chains or {}
        self._semaphore = semaphore
        self._max_retries = max_retries
        self._base_delay = base_delay
        self._max_delay = max_delay
        self._sleep = sleep_fn

    def _resolve_chain(self, output_schema: type[BaseModel]) -> list[ModelCandidate]:
        return self._role_chains.get(output_schema.__name__, self._default_chain)

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[TModel],
    ) -> TModel:
        chain = self._resolve_chain(output_schema)
        semaphore = self._semaphore or get_loop_semaphore()
        last_error: Exception | None = None

        async with semaphore:
            for idx, candidate in enumerate(chain):
                has_next = idx < len(chain) - 1
                # Retry with exponential backoff on 429 only when no fallback remains;
                # when a fallback candidate is available, fail over immediately on 429 or
                # connection errors so primary outages/rate limits do not stall callers.
                attempts = 1 if has_next else (self._max_retries + 1)
                for attempt in range(attempts):
                    try:
                        return await candidate.client.generate_structured(
                            system_prompt=system_prompt,
                            user_prompt=user_prompt,
                            output_schema=output_schema,
                        )
                    except Exception as exc:
                        last_error = exc
                        if is_rate_limit_error(exc):
                            if has_next:
                                logger.warning(
                                    "429 rate limit on %s; falling back immediately to %s",
                                    candidate.name,
                                    chain[idx + 1].name,
                                )
                                break
                            if attempt < self._max_retries:
                                retry_after = extract_retry_after_seconds(exc)
                                delay = compute_backoff_delay(
                                    attempt,
                                    base_delay=self._base_delay,
                                    max_delay=self._max_delay,
                                    retry_after=retry_after,
                                )
                                logger.warning(
                                    "429 rate limit on %s (retry %d/%d); backing off %.2fs "
                                    "(retry_after=%s)",
                                    candidate.name,
                                    attempt + 1,
                                    self._max_retries,
                                    delay,
                                    retry_after,
                                )
                                await self._sleep(delay)
                                continue
                            break

                        if has_next:
                            logger.warning(
                                "Upstream/connection error on %s (%s); falling back to %s",
                                candidate.name,
                                type(exc).__name__,
                                chain[idx + 1].name,
                            )
                            break
                        if isinstance(exc, UpstreamProviderError):
                            raise
                        logger.exception(
                            "LLM call failed cleanly with %s on %s",
                            type(exc).__name__,
                            candidate.name,
                        )
                        raise UpstreamProviderError(
                            "AI synthesis provider request failed. Please try again."
                        ) from exc

        if isinstance(last_error, RateLimitExceededError):
            raise last_error
        if last_error is not None and is_rate_limit_error(last_error):
            raise RateLimitExceededError(
                "AI provider rate limit exceeded. Please try again shortly."
            ) from last_error
        if isinstance(last_error, UpstreamProviderError):
            raise last_error
        raise UpstreamProviderError("All configured LLM providers and fallback models failed.")

    async def aclose(self) -> None:
        """Close any underlying provider SDK clients cleanly."""
        seen: set[int] = set()
        candidates = list(self._default_chain)
        for role_chain in self._role_chains.values():
            candidates.extend(role_chain)
        for candidate in candidates:
            if id(candidate.client) in seen:
                continue
            seen.add(id(candidate.client))
            close_fn = getattr(candidate.client, "aclose", None)
            if callable(close_fn):
                await close_fn()

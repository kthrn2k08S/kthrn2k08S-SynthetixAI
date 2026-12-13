"""Lightweight in-memory sliding-window per-IP rate limiter."""

import asyncio
import time
from collections import deque


class InMemoryRateLimiter:
    """Sliding-window rate limiter keyed by client IP with bounded key memory."""

    def __init__(
        self,
        *,
        max_requests: int = 10,
        window_seconds: int = 600,
        max_keys: int = 2000,
    ) -> None:
        self._max_requests = max(1, max_requests)
        self._window_seconds = max(1, window_seconds)
        self._max_keys = max(1, max_keys)
        self._lock = asyncio.Lock()
        self._hits: dict[str, deque[float]] = {}

    async def allow(self, key: str) -> tuple[bool, int]:
        """Record a request if under quota; return `(allowed, retry_after_seconds)`."""
        now = time.monotonic()
        cutoff = now - self._window_seconds

        async with self._lock:
            stale_keys = [
                k for k, timestamps in self._hits.items()
                if not timestamps or timestamps[-1] <= cutoff
            ]
            for stale_key in stale_keys:
                self._hits.pop(stale_key, None)

            timestamps = self._hits.get(key)
            if timestamps is None:
                while len(self._hits) >= self._max_keys:
                    oldest_key = next(iter(self._hits))
                    self._hits.pop(oldest_key, None)
                timestamps = deque()
                self._hits[key] = timestamps
            else:
                self._hits[key] = self._hits.pop(key)

            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= self._max_requests:
                retry_after = max(1, int(timestamps[0] + self._window_seconds - now) + 1)
                return False, retry_after

            timestamps.append(now)
            return True, 0

"""In-memory TTL run store, SSE replay/pub-sub, idempotency guard, and SHA-256 report cache."""

import asyncio
import hashlib
import json
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from pydantic import BaseModel

from app.core.errors import (
    IdempotencyConflictError,
    IdempotencyMismatchError,
    ValidationNotFoundError,
)
from app.schemas.common import APIErrorDetail, ValidationRunStatus
from app.schemas.debate import DebateTurn
from app.schemas.events import (
    AgentCompletedEvent,
    DebateOpponentCompletedEvent,
    DebateProponentCompletedEvent,
    DebateTurnCompletedEvent,
    RunQueuedEvent,
    SwarmStartedEvent,
    ValidationCompletedEvent,
    ValidationFailedEvent,
)
from app.schemas.retrieval import RetrievalSwarmResult
from app.schemas.validation import (
    OpponentArgument,
    ProponentArgument,
    ValidationCreateInput,
    ValidationReport,
    ValidationVerdict,
)

TERMINAL_STATUSES = frozenset({ValidationRunStatus.COMPLETED, ValidationRunStatus.FAILED})


def normalize_problem_statement(problem_statement: str) -> str:
    """Normalize whitespace and casing for deterministic cache matching."""
    return " ".join(problem_statement.strip().split()).lower()


def problem_statement_cache_key(
    problem_statement: str,
    focus_area: str | None = None,
) -> str:
    """Return SHA-256 hex digest of normalized (problemStatement, focusArea)."""
    normalized_problem = normalize_problem_statement(problem_statement)
    normalized_focus = (
        " ".join(focus_area.strip().split()).lower() if focus_area and focus_area.strip() else None
    )
    payload = json.dumps(
        {"problemStatement": normalized_problem, "focusArea": normalized_focus},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _payload_hash(payload: ValidationCreateInput) -> str:
    canonical = json.dumps(
        {
            "problemStatement": payload.problem_statement,
            "focusArea": payload.focus_area,
        },
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _build_cached_replay_events(report: ValidationReport) -> list[str]:
    """Synthesize a replayable SSE event sequence for a zero-token cached report."""
    events: list[BaseModel] = [RunQueuedEvent(validation_id=report.validation_id)]
    if report.retrieval is not None:
        events.append(
            SwarmStartedEvent(domains=[a.source_domain for a in report.retrieval.agents])
        )
        for agent in report.retrieval.agents:
            events.append(
                AgentCompletedEvent(
                    domain=agent.source_domain,
                    status=agent.status,
                    match_count=len(agent.items),
                    duration_ms=0,
                    highlight_title=agent.items[0].title if agent.items else None,
                    error_message=agent.error_message,
                )
            )
    for turn in report.rounds:
        events.append(DebateTurnCompletedEvent(turn=turn))
    if report.proponent is not None:
        events.append(DebateProponentCompletedEvent(argument=report.proponent))
    if report.opponent is not None:
        events.append(DebateOpponentCompletedEvent(argument=report.opponent))
    events.append(ValidationCompletedEvent(report=report))
    return [ev.model_dump_json(by_alias=True) for ev in events]


@dataclass
class ValidationRecord:
    """Mutable internal store entry wrapping an immutable Pydantic ValidationReport."""

    report: ValidationReport
    expires_at: datetime
    cache_key: str = ""
    events: list[str] = field(default_factory=list)
    subscribers: set[asyncio.Queue[str | None]] = field(default_factory=set)


@dataclass
class IdempotencyEntry:
    """Tracks an Idempotency-Key payload hash and target validationId."""

    request_hash: str
    validation_id: str
    expires_at: datetime


@dataclass
class CachedReportEntry:
    """Completed ValidationReport cached by normalized problemStatement SHA-256."""

    report: ValidationReport
    expires_at: datetime


class ValidationStore:
    """Task-safe in-memory run store with SSE replay, idempotency, and SHA-256 result cache."""

    def __init__(self, ttl_seconds: int = 1800, max_entries: int = 500) -> None:
        self._ttl = timedelta(seconds=ttl_seconds)
        self._max_entries = max(1, max_entries)
        self._lock = asyncio.Lock()
        self._records: dict[str, ValidationRecord] = {}
        self._idempotency: dict[str, IdempotencyEntry] = {}
        self._completed_cache: dict[str, CachedReportEntry] = {}

    def _store_record(self, validation_id: str, record: ValidationRecord) -> None:
        self._records.pop(validation_id, None)
        while len(self._records) >= self._max_entries:
            oldest_id = next(iter(self._records))
            evicted = self._records.pop(oldest_id, None)
            if evicted is not None:
                for queue in list(evicted.subscribers):
                    queue.put_nowait(None)
        self._records[validation_id] = record

    def _store_idempotency(self, key: str, entry: IdempotencyEntry) -> None:
        self._idempotency.pop(key, None)
        while len(self._idempotency) >= self._max_entries:
            oldest_key = next(iter(self._idempotency))
            self._idempotency.pop(oldest_key, None)
        self._idempotency[key] = entry

    def _store_cached_report(self, cache_key: str, entry: CachedReportEntry) -> None:
        self._completed_cache.pop(cache_key, None)
        while len(self._completed_cache) >= self._max_entries:
            oldest_key = next(iter(self._completed_cache))
            self._completed_cache.pop(oldest_key, None)
        self._completed_cache[cache_key] = entry

    def _evict_expired(self, now: datetime) -> None:
        expired_ids = [vid for vid, rec in self._records.items() if rec.expires_at <= now]
        for vid in expired_ids:
            rec = self._records.pop(vid, None)
            if rec:
                for queue in list(rec.subscribers):
                    queue.put_nowait(None)
        expired_keys = [k for k, entry in self._idempotency.items() if entry.expires_at <= now]
        for key in expired_keys:
            self._idempotency.pop(key, None)
        expired_cache = [
            k for k, entry in self._completed_cache.items() if entry.expires_at <= now
        ]
        for key in expired_cache:
            self._completed_cache.pop(key, None)

    async def create_or_reuse(
        self,
        payload: ValidationCreateInput,
        idempotency_key: str | None = None,
    ) -> tuple[ValidationReport, bool]:
        """Atomically claim idempotency, reuse SHA-256 cache if available, or start a run.

        Returns `(report, is_new_run)`. When `is_new_run` is False, callers MUST NOT
        dispatch retrieval or LLM execution.
        """
        now = datetime.now(UTC)
        req_hash = _payload_hash(payload)
        cache_key = problem_statement_cache_key(payload.problem_statement, payload.focus_area)

        async with self._lock:
            self._evict_expired(now)

            if idempotency_key is not None:
                existing_entry = self._idempotency.get(idempotency_key)
                if existing_entry is not None:
                    if existing_entry.request_hash != req_hash:
                        raise IdempotencyMismatchError()
                    existing_rec = self._records.get(existing_entry.validation_id)
                    if existing_rec is not None:
                        if existing_rec.report.status not in TERMINAL_STATUSES:
                            raise IdempotencyConflictError()
                        return existing_rec.report, False

            cached = self._completed_cache.get(cache_key)
            if cached is not None and cached.expires_at > now:
                self._completed_cache[cache_key] = self._completed_cache.pop(cache_key)
                validation_id = f"val_{uuid4().hex[:12]}"
                cloned_report = cached.report.model_copy(
                    update={
                        "validation_id": validation_id,
                        "problem_statement": payload.problem_statement,
                        "created_at": now,
                        "completed_at": now,
                    }
                )
                self._store_record(
                    validation_id,
                    ValidationRecord(
                        report=cloned_report,
                        expires_at=now + self._ttl,
                        cache_key=cache_key,
                        events=_build_cached_replay_events(cloned_report),
                    ),
                )
                if idempotency_key is not None:
                    self._store_idempotency(
                        idempotency_key,
                        IdempotencyEntry(
                            request_hash=req_hash,
                            validation_id=validation_id,
                            expires_at=now + self._ttl,
                        ),
                    )
                return cloned_report, False

            validation_id = f"val_{uuid4().hex[:12]}"
            report = ValidationReport(
                validation_id=validation_id,
                problem_statement=payload.problem_statement,
                status=ValidationRunStatus.QUEUED,
                created_at=now,
            )
            queued_event = RunQueuedEvent(validation_id=validation_id).model_dump_json(
                by_alias=True
            )
            record = ValidationRecord(
                report=report,
                expires_at=now + self._ttl,
                cache_key=cache_key,
                events=[queued_event],
            )
            self._store_record(validation_id, record)

            if idempotency_key is not None:
                self._store_idempotency(
                    idempotency_key,
                    IdempotencyEntry(
                        request_hash=req_hash,
                        validation_id=validation_id,
                        expires_at=now + self._ttl,
                    ),
                )

            return report, True

    async def get_report(self, validation_id: str) -> ValidationReport:
        """Fetch current report snapshot or raise ValidationNotFoundError."""
        now = datetime.now(UTC)
        async with self._lock:
            self._evict_expired(now)
            record = self._records.get(validation_id)
            if record is None:
                raise ValidationNotFoundError(validation_id)
            return record.report

    async def publish_event(self, validation_id: str, event: BaseModel) -> None:
        """Serialize a Pydantic SSE event, append to replay history, and notify subscribers."""
        serialized = event.model_dump_json(by_alias=True)
        async with self._lock:
            record = self._records.get(validation_id)
            if record is None:
                return
            record.events.append(serialized)
            is_terminal = record.report.status in TERMINAL_STATUSES
            for queue in list(record.subscribers):
                queue.put_nowait(serialized)
                if is_terminal:
                    queue.put_nowait(None)

    async def update_state(
        self,
        validation_id: str,
        *,
        status: ValidationRunStatus | None = None,
        retrieval: RetrievalSwarmResult | None = None,
        proponent: ProponentArgument | None = None,
        opponent: OpponentArgument | None = None,
        verdict: ValidationVerdict | None = None,
        rounds: list[DebateTurn] | None = None,
        error: APIErrorDetail | None = None,
        completed: bool = False,
    ) -> ValidationReport | None:
        """Atomically update fields on a stored ValidationReport and cache completed verdicts."""
        async with self._lock:
            record = self._records.get(validation_id)
            if record is None:
                return None
            updates: dict[str, object] = {}
            if status is not None:
                updates["status"] = status
            if retrieval is not None:
                updates["retrieval"] = retrieval
            if proponent is not None:
                updates["proponent"] = proponent
            if opponent is not None:
                updates["opponent"] = opponent
            if verdict is not None:
                updates["verdict"] = verdict
            if rounds is not None:
                updates["rounds"] = rounds
            if error is not None:
                updates["error"] = error
            if completed:
                updates["completed_at"] = datetime.now(UTC)
            record.report = record.report.model_copy(update=updates)

            if (
                record.report.status == ValidationRunStatus.COMPLETED
                and record.report.verdict is not None
            ):
                cache_key = record.cache_key or problem_statement_cache_key(
                    record.report.problem_statement
                )
                self._store_cached_report(
                    cache_key,
                    CachedReportEntry(
                        report=record.report,
                        expires_at=record.expires_at,
                    ),
                )

            return record.report

    async def mark_failed(
        self,
        validation_id: str,
        *,
        code: str,
        message: str,
    ) -> None:
        """Mark run failed and notify SSE subscribers."""
        detail = APIErrorDetail(code=code, message=message)
        await self.update_state(
            validation_id,
            status=ValidationRunStatus.FAILED,
            error=detail,
            completed=True,
        )
        await self.publish_event(validation_id, ValidationFailedEvent(error=detail))

    async def subscribe(
        self, validation_id: str, heartbeat_seconds: float = 15.0
    ) -> AsyncIterator[str]:
        """Yield historical SSE payloads immediately, then stream live events until terminal."""
        queue: asyncio.Queue[str | None] = asyncio.Queue()

        async with self._lock:
            record = self._records.get(validation_id)
            if record is None:
                raise ValidationNotFoundError(validation_id)
            history = list(record.events)
            is_terminal = record.report.status in TERMINAL_STATUSES
            if not is_terminal:
                record.subscribers.add(queue)

        try:
            for item in history:
                yield f"data: {item}\n\n"
            if is_terminal:
                return

            while True:
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=heartbeat_seconds)
                except TimeoutError:
                    yield ": ping\n\n"
                    continue
                if item is None:
                    break
                yield f"data: {item}\n\n"
        finally:
            async with self._lock:
                record = self._records.get(validation_id)
                if record is not None:
                    record.subscribers.discard(queue)

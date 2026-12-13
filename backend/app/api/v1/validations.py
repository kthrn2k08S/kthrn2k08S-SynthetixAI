"""Validation REST + Server-Sent Events (SSE) API endpoints."""

import asyncio
import math
from typing import Annotated

from fastapi import APIRouter, Header, Query, Request, status
from fastapi.responses import StreamingResponse

from app.core.config import Settings
from app.core.errors import RateLimitExceededError
from app.schemas.common import PaginationMeta, SourceDomain
from app.schemas.validation import (
    ValidationAcceptedResponse,
    ValidationCreateInput,
    ValidationReport,
)
from app.services.debate.engine import DebateEngine, execute_validation_pipeline
from app.services.llm.base import create_judge_llm_client, create_llm_client
from app.services.retrieval.swarm import RetrievalSwarm, build_default_connectors
from app.services.validation_store import ValidationStore

router = APIRouter(prefix="/validations", tags=["validations"])
_DEFAULT_CREATE_LLM_CLIENT = create_llm_client
_DEFAULT_CREATE_JUDGE_LLM_CLIENT = create_judge_llm_client


def _build_pipeline_components(
    request: Request,
) -> tuple[ValidationStore, RetrievalSwarm, DebateEngine]:
    settings: Settings = request.app.state.settings
    store: ValidationStore = request.app.state.validation_store
    http_client = request.app.state.http_client

    connectors = build_default_connectors(http_client, settings)
    swarm = RetrievalSwarm(connectors, timeout_seconds=settings.retrieval_timeout_seconds)

    if create_llm_client is _DEFAULT_CREATE_LLM_CLIENT:
        debate_client = getattr(request.app.state, "debate_llm_client", None)
        if debate_client is None:
            debate_client = create_llm_client(settings)
            request.app.state.debate_llm_client = debate_client
    else:
        debate_client = create_llm_client(settings)

    if (
        create_llm_client is not _DEFAULT_CREATE_LLM_CLIENT
        and create_judge_llm_client is _DEFAULT_CREATE_JUDGE_LLM_CLIENT
    ):
        judge_client = debate_client
    elif create_judge_llm_client is _DEFAULT_CREATE_JUDGE_LLM_CLIENT:
        judge_client = getattr(request.app.state, "judge_llm_client", None)
        if judge_client is None:
            judge_client = create_judge_llm_client(settings)
            request.app.state.judge_llm_client = judge_client
    else:
        judge_client = create_judge_llm_client(settings)

    debate_engine = DebateEngine.from_clients(
        debate_client=debate_client,
        judge_client=judge_client,
        turn_delay_seconds=settings.debate_turn_delay_seconds,
    )
    return store, swarm, debate_engine


@router.post(
    "",
    response_model=ValidationAcceptedResponse,
    response_model_by_alias=True,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_validation(
    request: Request,
    payload: ValidationCreateInput,
    idempotency_key: Annotated[
        str | None,
        Header(alias="Idempotency-Key", min_length=8, max_length=128),
    ] = None,
) -> ValidationAcceptedResponse:
    """Validate ingress payload, enforce Idempotency-Key, and spawn async pipeline."""
    rate_limiter = getattr(request.app.state, "rate_limiter", None)
    if rate_limiter is not None:
        client_ip = request.client.host if request.client else "unknown"
        allowed, retry_after = await rate_limiter.allow(client_ip)
        if not allowed:
            raise RateLimitExceededError(
                f"Too many validation requests. Please retry in {retry_after} seconds."
            )

    store, swarm, debate_engine = _build_pipeline_components(request)
    report, is_new_run = await store.create_or_reuse(payload, idempotency_key=idempotency_key)

    if is_new_run:
        task = asyncio.create_task(
            execute_validation_pipeline(
                validation_id=report.validation_id,
                payload=payload,
                store=store,
                swarm=swarm,
                debate_engine=debate_engine,
            )
        )
        # Keep a reference on app state to prevent premature GC of background tasks
        active_tasks: set[asyncio.Task[None]] = getattr(request.app.state, "active_tasks", set())
        request.app.state.active_tasks = active_tasks
        active_tasks.add(task)
        task.add_done_callback(active_tasks.discard)

    return ValidationAcceptedResponse(
        validation_id=report.validation_id,
        status=report.status,
        events_url=f"/api/v1/validations/{report.validation_id}/events",
        result_url=f"/api/v1/validations/{report.validation_id}",
    )


@router.get(
    "/{validation_id}",
    response_model=ValidationReport,
    response_model_by_alias=True,
)
async def get_validation(
    request: Request,
    validation_id: str,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=50)] = 20,
    domain: SourceDomain | None = None,
) -> ValidationReport:
    """Fetch validation run status and report with domain filtering & pagination."""
    store: ValidationStore = request.app.state.validation_store
    report = await store.get_report(validation_id)

    if report.verdict is None:
        return report

    filtered = report.verdict.matched_items
    if domain is not None:
        filtered = [item for item in filtered if item.source_domain == domain]

    total_items = len(filtered)
    total_pages = math.ceil(total_items / page_size) if total_items > 0 else 0
    start = (page - 1) * page_size
    paged_items = filtered[start : start + page_size]

    updated_verdict = report.verdict.model_copy(update={"matched_items": paged_items})
    pagination = PaginationMeta(
        page=page,
        page_size=page_size,
        total_items=total_items,
        total_pages=total_pages,
    )
    return report.model_copy(
        update={"verdict": updated_verdict, "matched_items_pagination": pagination}
    )


@router.get("/{validation_id}/events")
async def stream_validation_events(
    request: Request,
    validation_id: str,
) -> StreamingResponse:
    """Stream Server-Sent Events (history replay + live updates) for a validation run."""
    store: ValidationStore = request.app.state.validation_store
    # Verify existence before starting stream so 404 returns unified APIErrorResponse
    await store.get_report(validation_id)

    return StreamingResponse(
        store.subscribe(validation_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

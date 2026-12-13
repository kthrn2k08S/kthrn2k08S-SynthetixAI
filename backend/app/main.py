"""FastAPI application factory with lifespan httpx pool, CORS, and unified error handling."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import health, validations
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.rate_limiter import InMemoryRateLimiter
from app.services.validation_store import ValidationStore


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the SynthetixAI FastAPI application."""
    resolved_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        limits = httpx.Limits(max_connections=40, max_keepalive_connections=20)
        headers = {"User-Agent": "SynthetixAI/1.0 (+https://github.com/synthetixai)"}
        async with httpx.AsyncClient(
            limits=limits,
            headers=headers,
            follow_redirects=True,
            timeout=httpx.Timeout(resolved_settings.retrieval_timeout_seconds),
        ) as http_client:
            app.state.settings = resolved_settings
            app.state.http_client = http_client
            app.state.validation_store = ValidationStore(
                ttl_seconds=resolved_settings.validation_ttl_seconds
            )
            app.state.rate_limiter = InMemoryRateLimiter(max_requests=10, window_seconds=600)
            app.state.debate_llm_client = None
            app.state.judge_llm_client = None
            try:
                yield
            finally:
                for attr in ("debate_llm_client", "judge_llm_client"):
                    client = getattr(app.state, attr, None)
                    close_fn = getattr(client, "aclose", None)
                    if callable(close_fn):
                        await close_fn()

    app = FastAPI(
        title="SynthetixAI Idea Validator API",
        version=resolved_settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def attach_request_id(request: Request, call_next):  # type: ignore[no-untyped-def]
        request.state.request_id = request.headers.get("x-request-id") or str(uuid4())
        response = await call_next(request)
        response.headers["x-request-id"] = request.state.request_id
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    register_exception_handlers(app)
    app.include_router(health.router, prefix="/api/v1")
    app.include_router(validations.router, prefix="/api/v1")
    return app


app = create_app()

"""Unit tests for OpenAI-compat routing, dedicated Judge, fallback & Semaphore(1)."""

import asyncio

import pytest

from app.core.config import Settings
from app.core.errors import RateLimitExceededError, UpstreamProviderError
from app.schemas.common import VerdictClassification
from app.schemas.validation import ActionableRecommendation, ProponentArgument
from app.services.debate.judge import JudgeVerdictDraft
from app.services.llm.base import (
    GEMINI_OPENAI_BASE_URL,
    create_judge_llm_client,
    create_llm_client,
)
from app.services.llm.openai_client import OpenAILLMClient
from app.services.llm.resilient_client import ModelCandidate, ResilientLLMClient


def _sample_proponent() -> ProponentArgument:
    return ProponentArgument(
        thesis="Strong technical feasibility using open APIs.",
        supporting_points=["Fast MVP", "Clear developer pain point"],
        feasibility_highlights=["Zero-config setup"],
        cited_evidence_ids=[],
    )


def _sample_judge() -> JudgeVerdictDraft:
    return JudgeVerdictDraft(
        overall_similarity_percentage=45,
        viability_novelty_rating=8,
        verdict=VerdictClassification.UNSOLVED,
        verdict_rationale="Meaningful differentiation gap exists across retrieved prior art.",
        matched_evaluations=[],
        recommendations=[
            ActionableRecommendation(
                rank=i,
                title=f"Pivot {i}",
                action=f"Implement targeted capability {i} for niche workflow.",
                differentiation_impact=f"Improves uniqueness {i}.",
            )
            for i in range(1, 11)
        ],
        judge_synthesis="Balanced synthesis combining Proponent and Opponent arguments.",
    )


def test_debate_client_routes_gemini_via_openai_compat_and_fallback() -> None:
    settings = Settings(
        _env_file=None,
        llm_provider="gemini",
        gemini_api_key="test-gemini-key",  # type: ignore[arg-type]
        fallback_api_key="test-fallback-key",  # type: ignore[arg-type]
        fallback_base_url="https://openrouter.ai/api/v1",
        fallback_model="meta-llama/llama-3.3-70b-instruct",
    )
    client = create_llm_client(settings)
    assert isinstance(client, ResilientLLMClient)

    chain = client._default_chain
    assert [c.name for c in chain] == [
        "gemini:gemini-3.1-flash-lite",
        "gemini:gemini-3.8-flash",
        "fallback:meta-llama/llama-3.3-70b-instruct",
    ]
    assert isinstance(chain[0].client, OpenAILLMClient)
    assert chain[0].client.base_url == GEMINI_OPENAI_BASE_URL
    assert isinstance(chain[2].client, OpenAILLMClient)
    assert chain[2].client.base_url == "https://openrouter.ai/api/v1"


def test_dedicated_judge_settings_route_independently() -> None:
    settings = Settings(
        _env_file=None,
        llm_provider="gemini",
        gemini_api_key="test-gemini-key",  # type: ignore[arg-type]
        judge_llm_provider="openai",
        judge_api_key="test-judge-openai-key",  # type: ignore[arg-type]
        judge_base_url="https://api.groq.com/openai/v1",
        judge_model="gpt-4o-mini",
        fallback_api_key="test-fallback-key",  # type: ignore[arg-type]
        fallback_base_url="https://openrouter.ai/api/v1",
        fallback_model="llama-3.3-70b-versatile",
    )
    judge_client = create_judge_llm_client(settings)
    assert isinstance(judge_client, ResilientLLMClient)

    chain = judge_client._default_chain
    assert [c.name for c in chain] == [
        "judge:openai:gpt-4o-mini",
        "fallback:llama-3.3-70b-versatile",
    ]
    assert isinstance(chain[0].client, OpenAILLMClient)
    assert chain[0].client.base_url == "https://api.groq.com/openai/v1"
    assert chain[0].client.model == "gpt-4o-mini"


def test_judge_defaults_to_primary_provider_when_judge_overrides_omitted() -> None:
    settings = Settings(
        _env_file=None,
        llm_provider="openai",
        openai_api_key="test-openai-key",  # type: ignore[arg-type]
        openai_model="gpt-4o-mini",
    )
    judge_client = create_judge_llm_client(settings)
    assert isinstance(judge_client, ResilientLLMClient)
    assert [c.name for c in judge_client._default_chain] == ["judge:openai:gpt-4o-mini"]
    assert isinstance(judge_client._default_chain[0].client, OpenAILLMClient)
    assert judge_client._default_chain[0].client.base_url is None


async def test_immediate_fallback_on_429_and_connection_error() -> None:
    attempts: list[str] = []
    sleeps: list[float] = []

    class _FailingClient:
        def __init__(self, label: str, exc: Exception) -> None:
            self._label = label
            self._exc = exc

        async def generate_structured(self, *, system_prompt, user_prompt, output_schema):
            attempts.append(self._label)
            raise self._exc

    class _SuccessFallback:
        async def generate_structured(self, *, system_prompt, user_prompt, output_schema):
            attempts.append("fallback")
            return _sample_judge()

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    # Primary connection error + secondary 429 -> immediately reach fallback with 0 sleep
    client = ResilientLLMClient(
        default_chain=[
            ModelCandidate(
                "gemini:primary",
                _FailingClient("conn_err", UpstreamProviderError("All connection attempts failed")),
            ),
            ModelCandidate(
                "gemini:secondary",
                _FailingClient("rate_limit", RateLimitExceededError("429 RESOURCE_EXHAUSTED")),
            ),
            ModelCandidate("fallback:openrouter", _SuccessFallback()),
        ],
        max_retries=2,
        sleep_fn=fake_sleep,
    )

    result = await client.generate_structured(
        system_prompt="sys",
        user_prompt="usr",
        output_schema=JudgeVerdictDraft,
    )
    assert result.viability_novelty_rating == 8
    assert attempts == ["conn_err", "rate_limit", "fallback"]
    assert sleeps == []


async def test_final_candidate_429_uses_exponential_backoff_and_raises() -> None:
    sleeps: list[float] = []

    class _Always429:
        async def generate_structured(self, *, system_prompt, user_prompt, output_schema):
            raise RuntimeError("HTTP 429 Too Many Requests")

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    client = ResilientLLMClient(
        default_chain=[ModelCandidate("fallback:openrouter", _Always429())],
        max_retries=2,
        base_delay=1.0,
        max_delay=10.0,
        sleep_fn=fake_sleep,
    )
    with pytest.raises(RateLimitExceededError) as exc_info:
        await client.generate_structured(
            system_prompt="sys",
            user_prompt="usr",
            output_schema=ProponentArgument,
        )
    assert exc_info.value.status_code == 429
    assert len(sleeps) == 2
    assert 0.5 <= sleeps[0] <= 1.0
    assert 1.0 <= sleeps[1] <= 2.0


async def test_semaphore_guards_concurrent_callers_to_one_at_a_time() -> None:
    active = 0
    max_active = 0

    class _SlowCaller:
        async def generate_structured(self, *, system_prompt, user_prompt, output_schema):
            nonlocal active, max_active
            active += 1
            max_active = max(max_active, active)
            await asyncio.sleep(0.03)
            active -= 1
            return _sample_proponent()

    client = ResilientLLMClient(
        default_chain=[ModelCandidate("gemini:gemini-3.1-flash-lite", _SlowCaller())],
    )
    await asyncio.gather(
        client.generate_structured(
            system_prompt="s", user_prompt="u", output_schema=ProponentArgument
        ),
        client.generate_structured(
            system_prompt="s", user_prompt="u", output_schema=ProponentArgument
        ),
        client.generate_structured(
            system_prompt="s", user_prompt="u", output_schema=ProponentArgument
        ),
    )
    assert max_active == 1


async def test_429_respects_retry_after_header_and_default_5_10_20_backoff() -> None:
    """Defaults give 3 retries (5s, 10s, 20s) and honor Retry-After headers when present."""
    defaults = Settings(_env_file=None)
    assert defaults.llm_max_retries == 3
    assert defaults.llm_retry_base_delay_seconds == 5.0
    assert defaults.llm_retry_max_delay_seconds == 20.0
    assert defaults.debate_turn_delay_seconds == 3.0

    sleeps: list[float] = []
    calls = 0

    class _FakeResponse:
        status_code = 429
        headers = {"Retry-After": "7.5"}

    class _HeaderRateLimitError(Exception):
        status_code = 429
        response = _FakeResponse()

    class _RecoverAfterRetries:
        async def generate_structured(self, *, system_prompt, user_prompt, output_schema):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise RateLimitExceededError("429", retry_after=7.5) from _HeaderRateLimitError()
            if calls <= 3:
                raise RuntimeError("HTTP 429 Too Many Requests")
            return _sample_proponent()

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    client = ResilientLLMClient(
        default_chain=[ModelCandidate("gemini:gemini-3.1-flash-lite", _RecoverAfterRetries())],
        sleep_fn=fake_sleep,
    )
    result = await client.generate_structured(
        system_prompt="s",
        user_prompt="u",
        output_schema=ProponentArgument,
    )

    assert result.role == "PROPONENT"
    assert calls == 4
    assert len(sleeps) == 3
    assert sleeps[0] == 7.5
    assert 5.0 <= sleeps[1] <= 10.0
    assert 10.0 <= sleeps[2] <= 20.0

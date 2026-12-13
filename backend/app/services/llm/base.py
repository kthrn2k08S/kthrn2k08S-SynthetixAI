"""LLM client abstractions and OpenAI-compatible provider factories (Debate & Judge)."""

from typing import TYPE_CHECKING, Protocol, TypeVar

from pydantic import BaseModel

from app.core.errors import UpstreamProviderError
from app.services.llm.openai_client import OpenAILLMClient
from app.services.llm.resilient_client import ModelCandidate, ResilientLLMClient

if TYPE_CHECKING:
    from app.core.config import Settings

TModel = TypeVar("TModel", bound=BaseModel)

GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


class LLMClient(Protocol):
    """Provider-agnostic async structured output client."""

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[TModel],
    ) -> TModel:
        """Generate and strictly validate a Pydantic model response."""


def _secret_value(secret: object) -> str:
    if secret is None:
        return ""
    getter = getattr(secret, "get_secret_value", None)
    if callable(getter):
        return str(getter()).strip()
    return str(secret).strip()


def _build_fallback_candidate(settings: "Settings") -> ModelCandidate | None:
    key = _secret_value(settings.fallback_api_key)
    base_url = (settings.fallback_base_url or "").strip()
    if not key or not base_url:
        return None
    return ModelCandidate(
        name=f"fallback:{settings.fallback_model}",
        client=OpenAILLMClient(
            api_key=key,
            base_url=base_url,
            model=settings.fallback_model,
        ),
    )


def _dedupe_candidates(candidates: list[ModelCandidate]) -> list[ModelCandidate]:
    seen: set[str] = set()
    unique: list[ModelCandidate] = []
    for cand in candidates:
        if cand.name in seen:
            continue
        seen.add(cand.name)
        unique.append(cand)
    return unique


def _build_resilient(
    candidates: list[ModelCandidate],
    settings: "Settings",
) -> ResilientLLMClient:
    return ResilientLLMClient(
        default_chain=candidates,
        max_retries=settings.llm_max_retries,
        base_delay=settings.llm_retry_base_delay_seconds,
        max_delay=settings.llm_retry_max_delay_seconds,
    )


def create_llm_client(settings: "Settings") -> LLMClient:
    """Build the Debate (Proponent/Opponent) LLM client via OpenAI-compatible transport."""
    fallback = _build_fallback_candidate(settings)
    tail = [fallback] if fallback else []

    if settings.llm_provider == "gemini":
        gemini_key = _secret_value(settings.gemini_api_key)
        if not gemini_key:
            if fallback:
                return _build_resilient([fallback], settings)
            raise UpstreamProviderError("GEMINI_API_KEY is not configured in the environment.")

        debate_cand = ModelCandidate(
            name=f"gemini:{settings.gemini_debate_model}",
            client=OpenAILLMClient(
                api_key=gemini_key,
                base_url=GEMINI_OPENAI_BASE_URL,
                model=settings.gemini_debate_model,
            ),
        )
        judge_model_cand = ModelCandidate(
            name=f"gemini:{settings.gemini_judge_model}",
            client=OpenAILLMClient(
                api_key=gemini_key,
                base_url=GEMINI_OPENAI_BASE_URL,
                model=settings.gemini_judge_model,
            ),
        )
        return _build_resilient(
            _dedupe_candidates([debate_cand, judge_model_cand, *tail]),
            settings,
        )

    openai_key = _secret_value(settings.openai_api_key)
    if not openai_key:
        if fallback:
            return _build_resilient([fallback], settings)
        raise UpstreamProviderError("OPENAI_API_KEY is not configured in the environment.")

    primary = ModelCandidate(
        name=f"openai:{settings.openai_model}",
        client=OpenAILLMClient(api_key=openai_key, model=settings.openai_model),
    )
    return _build_resilient([primary, *tail], settings)


def create_judge_llm_client(settings: "Settings") -> LLMClient:
    """Build the dedicated Judge LLM client using JUDGE_* settings with provider fallback."""
    fallback = _build_fallback_candidate(settings)
    tail = [fallback] if fallback else []

    provider = settings.judge_llm_provider or settings.llm_provider
    explicit_key = _secret_value(settings.judge_api_key)
    explicit_base_url = (settings.judge_base_url or "").strip() or None
    explicit_model = (settings.judge_model or "").strip() or None

    if provider == "gemini" and explicit_base_url is None and not explicit_key:
        api_key = _secret_value(settings.gemini_api_key)
        if not api_key:
            if fallback:
                return _build_resilient([fallback], settings)
            raise UpstreamProviderError("GEMINI_API_KEY is not configured in the environment.")
        model = explicit_model or settings.gemini_judge_model
        primary = ModelCandidate(
            name=f"judge:gemini:{model}",
            client=OpenAILLMClient(
                api_key=api_key,
                base_url=GEMINI_OPENAI_BASE_URL,
                model=model,
            ),
        )
        secondary = ModelCandidate(
            name=f"judge:gemini:{settings.gemini_debate_model}",
            client=OpenAILLMClient(
                api_key=api_key,
                base_url=GEMINI_OPENAI_BASE_URL,
                model=settings.gemini_debate_model,
            ),
        )
        return _build_resilient(_dedupe_candidates([primary, secondary, *tail]), settings)

    # Dedicated Judge provider (openai or custom OpenAI-compatible JUDGE_BASE_URL)
    default_key = (
        _secret_value(settings.gemini_api_key)
        if provider == "gemini"
        else _secret_value(settings.openai_api_key)
    )
    api_key = explicit_key or default_key
    if not api_key:
        if fallback:
            return _build_resilient([fallback], settings)
        raise UpstreamProviderError(
            "JUDGE_API_KEY (or default provider API key) is not configured in the environment."
        )

    base_url = explicit_base_url or (GEMINI_OPENAI_BASE_URL if provider == "gemini" else None)
    model = explicit_model or (
        settings.gemini_judge_model if provider == "gemini" else settings.openai_model
    )
    primary = ModelCandidate(
        name=f"judge:{provider}:{model}",
        client=OpenAILLMClient(api_key=api_key, base_url=base_url, model=model),
    )
    return _build_resilient(_dedupe_candidates([primary, *tail]), settings)

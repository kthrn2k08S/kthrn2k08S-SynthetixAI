"""OpenAI & OpenAI-compatible structured output client (OpenAI, Gemini OpenAI-compat, Groq)."""

import json
import logging
from typing import TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from app.core.errors import RateLimitExceededError, UpstreamProviderError
from app.services.llm.rate_limit import extract_retry_after_seconds, is_rate_limit_error

logger = logging.getLogger(__name__)
TModel = TypeVar("TModel", bound=BaseModel)


class OpenAILLMClient:
    """Async OpenAI-compatible client enforcing Pydantic structured output at the boundary."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str | None = None,
    ) -> None:
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url or None,
            max_retries=0,
        )
        self.model = model
        self.base_url = base_url

    async def _generate_json_object_fallback(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[TModel],
    ) -> TModel:
        schema_json = json.dumps(output_schema.model_json_schema(), ensure_ascii=False)
        augmented_system = (
            f"{system_prompt}\n\n"
            "Respond ONLY with valid JSON conforming strictly to this JSON Schema:\n"
            f"{schema_json}"
        )
        try:
            completion = await self._client.chat.completions.create(
                model=self.model,
                temperature=0.2,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": augmented_system},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except Exception as exc:
            if is_rate_limit_error(exc):
                retry_after = extract_retry_after_seconds(exc)
                logger.warning(
                    "Provider rate limit (429) on model %s (retry_after=%s): %s",
                    self.model,
                    retry_after,
                    exc,
                )
                raise RateLimitExceededError(
                    "AI provider rate limit exceeded. Please try again shortly.",
                    retry_after=retry_after,
                ) from exc
            logger.exception("OpenAI-compatible request failed on model %s", self.model)
            raise UpstreamProviderError(
                "AI synthesis provider request failed. Please try again."
            ) from exc

        content = completion.choices[0].message.content if completion.choices else None
        if not content:
            raise UpstreamProviderError("OpenAI-compatible provider returned empty content.")
        try:
            return output_schema.model_validate_json(content)
        except ValidationError as exc:
            logger.warning(
                "OpenAI-compatible output validation failed on %s: %s",
                self.model,
                exc,
            )
            raise UpstreamProviderError(
                "AI synthesis response failed strict output schema validation."
            ) from exc

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[TModel],
    ) -> TModel:
        try:
            completion = await self._client.beta.chat.completions.parse(
                model=self.model,
                temperature=0.2,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format=output_schema,
            )
        except Exception as exc:
            if is_rate_limit_error(exc):
                retry_after = extract_retry_after_seconds(exc)
                logger.warning(
                    "OpenAI rate limit (429) on model %s (retry_after=%s): %s",
                    self.model,
                    retry_after,
                    exc,
                )
                raise RateLimitExceededError(
                    "AI provider rate limit exceeded. Please try again shortly.",
                    retry_after=retry_after,
                ) from exc
            status_code = getattr(exc, "status_code", None)
            if self.base_url and status_code in (400, 404, 422):
                return await self._generate_json_object_fallback(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    output_schema=output_schema,
                )
            logger.exception("OpenAI structured request failed on model %s", self.model)
            raise UpstreamProviderError(
                "AI synthesis provider request failed. Please try again."
            ) from exc

        message = completion.choices[0].message if completion.choices else None
        if message is None:
            raise UpstreamProviderError("OpenAI returned no completion choices.")

        try:
            if message.parsed is not None:
                return output_schema.model_validate_json(message.parsed.model_dump_json())
            if message.content:
                return output_schema.model_validate_json(message.content)
        except ValidationError as exc:
            logger.warning("OpenAI structured output validation failed on %s: %s", self.model, exc)
            raise UpstreamProviderError(
                "AI synthesis response failed strict output schema validation."
            ) from exc

        raise UpstreamProviderError("OpenAI returned an empty structured response.")

    async def aclose(self) -> None:
        """Close the underlying AsyncOpenAI HTTP transport."""
        await self._client.close()

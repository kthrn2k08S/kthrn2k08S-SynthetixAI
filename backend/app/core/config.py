"""Environment-driven application configuration (zero hardcoded secrets)."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded strictly from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    app_version: str = "1.0.0"

    llm_provider: Literal["gemini", "openai"] = "gemini"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.8-flash"
    gemini_judge_model: str = "gemini-3.8-flash"
    gemini_debate_model: str = "gemini-3.1-flash-lite"
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4o-mini"

    judge_llm_provider: Literal["gemini", "openai"] | None = None
    judge_api_key: SecretStr | None = None
    judge_base_url: str | None = None
    judge_model: str | None = None

    fallback_api_key: SecretStr | None = None
    fallback_base_url: str | None = None
    fallback_model: str = "llama-3.3-70b-versatile"

    llm_max_retries: int = Field(default=3, ge=0, le=10)
    llm_retry_base_delay_seconds: float = Field(default=5.0, gt=0.0, le=60.0)
    llm_retry_max_delay_seconds: float = Field(default=20.0, gt=0.0, le=120.0)
    debate_turn_delay_seconds: float = Field(default=3.0, ge=0.0, le=30.0)

    github_token: SecretStr | None = None
    semantic_scholar_api_key: SecretStr | None = None
    openalex_email: str | None = None
    serper_api_key: SecretStr | None = None
    patentsview_api_key: SecretStr | None = None
    tavily_api_key: SecretStr | None = None

    cors_origins: str = "http://localhost:3000"
    retrieval_timeout_seconds: float = Field(default=60.0, gt=0.0, le=180.0)
    validation_ttl_seconds: int = Field(default=1800, ge=60)

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings."""
    return Settings()

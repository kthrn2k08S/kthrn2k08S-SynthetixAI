"""Health check endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.validation import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, response_model_by_alias=True)
async def get_health(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    """Return service health and active LLM provider name."""
    provider = "GEMINI" if settings.llm_provider == "gemini" else "OPENAI"
    return HealthResponse(
        status="OK",
        llm_provider=provider,
        version=settings.app_version,
    )

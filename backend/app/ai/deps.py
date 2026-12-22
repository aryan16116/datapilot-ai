from typing import Any

from app.ai.gemini import GeminiProvider
from app.ai.provider import PlanProvider
from app.config import get_settings


class UnavailableProvider:
    """Used when no API key is set."""

    def generate_plan(
        self,
        question: str,
        schema: dict[str, str],
        value_hints: dict[str, list[str]] | None = None,
    ) -> dict[str, Any]:
        return {"status": "unsupported", "message": "No AI provider is configured yet."}


def get_plan_provider() -> PlanProvider:
    settings = get_settings()
    if not settings.gemini_api_key:
        return UnavailableProvider()
    return GeminiProvider(api_key=settings.gemini_api_key, model=settings.gemini_model)
import os
from typing import Any

from app.ai.gemini import DEFAULT_MODEL, GeminiProvider
from app.ai.provider import PlanProvider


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
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        return UnavailableProvider()
    return GeminiProvider(api_key=api_key, model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL))
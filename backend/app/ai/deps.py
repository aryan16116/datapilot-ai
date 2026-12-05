from typing import Any

from app.ai.provider import PlanProvider


class UnavailableProvider:
    """Default until a real LLM provider is configured."""

    def generate_plan(self, question: str, schema: dict[str, str]) -> dict[str, Any]:
        return {"status": "unsupported", "message": "No AI provider is configured yet."}


def get_plan_provider() -> PlanProvider:
    return UnavailableProvider()
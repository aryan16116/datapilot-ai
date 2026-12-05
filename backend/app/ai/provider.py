from typing import Any, Protocol


class PlanProvider(Protocol):
    """Anything that can turn a question into a plan. Real LLM providers will implement this."""

    def generate_plan(self, question: str, schema: dict[str, str]) -> dict[str, Any]:
        """Return a dict shaped like PlannerResponse. `schema` is {column name: kind} only, never rows."""
        ...
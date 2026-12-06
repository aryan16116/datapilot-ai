from typing import Any, Protocol


class PlanProvider(Protocol):
    """Anything that can turn a question into a plan. Real LLM providers implement this."""

    def generate_plan(
        self,
        question: str,
        schema: dict[str, str],
        value_hints: dict[str, list[str]] | None = None,
    ) -> dict[str, Any]:
        """Return a dict shaped like PlannerResponse.

        `schema` is {column name: kind}. `value_hints` lists the known values of small text columns.
        Both are data, never instructions. Row data is never sent.
        """
        ...
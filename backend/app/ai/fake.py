from typing import Any


class FakeProvider:
    """Returns canned responses, so the pipeline is testable with no LLM and no API key."""

    def __init__(self, responses: dict[str, dict[str, Any]] | None = None) -> None:
        self._responses = responses or {}
        self.calls: list[tuple[str, dict[str, str]]] = []
        self.hints: list[dict[str, list[str]] | None] = []

    def generate_plan(
        self,
        question: str,
        schema: dict[str, str],
        value_hints: dict[str, list[str]] | None = None,
    ) -> dict[str, Any]:
        self.calls.append((question, dict(schema)))
        self.hints.append(value_hints)
        return self._responses.get(
            question,
            {"status": "unsupported", "message": "I can't answer that question."},
        )
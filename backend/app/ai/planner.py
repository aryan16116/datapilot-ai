from typing import Any

import pandas as pd
from pydantic import ValidationError

from app.ai.provider import PlanProvider
from app.ai.schemas import PlannerResponse
from app.analytics.executor import execute_plan
from app.analytics.validator import PlanValidationError
from app.profiling.profile import profile_dataframe

MAX_HINT_VALUES = 12
MAX_HINT_LENGTH = 40


def build_value_hints(df: pd.DataFrame, schema: dict[str, str]) -> dict[str, list[str]]:
    """Known values of small text columns, so 'among products' can map to a real value.

    This sends some cell values to the provider, so it is limited to short text columns
    with few distinct values.
    """
    hints: dict[str, list[str]] = {}
    for name, kind in schema.items():
        if kind != "categorical":
            continue
        values = df[name].dropna().astype(str).unique().tolist()
        if 0 < len(values) <= MAX_HINT_VALUES:
            hints[name] = [value[:MAX_HINT_LENGTH] for value in values]
    return hints


def answer_question(
    df: pd.DataFrame,
    question: str,
    provider: PlanProvider,
    include_value_hints: bool = True,
) -> dict[str, Any]:
    """Question -> provider plan -> validation -> execution. The provider's output is never trusted."""
    schema = {c["name"]: c["kind"] for c in profile_dataframe(df)["columns"]}
    hints = build_value_hints(df, schema) if include_value_hints else None
    raw = provider.generate_plan(question, schema, hints)

    try:
        response = PlannerResponse.model_validate(raw)
    except ValidationError:
        return {"status": "invalid_plan", "message": "The planner's reply did not follow the required format."}

    if response.plan is None:
        return {"status": response.status, "message": response.message}

    try:
        result = execute_plan(df, response.plan)
    except PlanValidationError as exc:
        return {"status": "rejected", "errors": exc.errors}

    return {"status": "ok", "plan": response.plan.model_dump(mode="json"), **result}
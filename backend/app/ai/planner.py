from typing import Any

import pandas as pd
from pydantic import ValidationError

from app.ai.provider import PlanProvider
from app.ai.schemas import PlannerResponse
from app.analytics.executor import execute_plan
from app.analytics.validator import PlanValidationError
from app.profiling.profile import profile_dataframe


def answer_question(df: pd.DataFrame, question: str, provider: PlanProvider) -> dict[str, Any]:
    """Question -> provider plan -> validation -> execution. The provider's output is never trusted."""
    # Only column names and kinds leave this function, never row values.
    schema = {c["name"]: c["kind"] for c in profile_dataframe(df)["columns"]}
    raw = provider.generate_plan(question, schema)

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
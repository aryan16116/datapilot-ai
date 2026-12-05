from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.analytics.plan import QueryPlan


class PlannerResponse(BaseModel):
    """What a provider must return. Anything else is rejected."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["plan", "unsupported", "needs_clarification"]
    plan: QueryPlan | None = None
    message: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.status == "plan":
            if self.plan is None:
                raise ValueError("status 'plan' requires a plan")
        else:
            if self.plan is not None:
                raise ValueError(f"status '{self.status}' must not include a plan")
            if not self.message:
                raise ValueError(f"status '{self.status}' requires a message")
        return self
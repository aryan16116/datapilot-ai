from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

Scalar = str | int | float | bool


class Aggregation(StrEnum):
    SUM = "sum"
    AVG = "avg"
    MIN = "min"
    MAX = "max"
    MEDIAN = "median"
    COUNT = "count"
    COUNT_DISTINCT = "count_distinct"
    COUNT_MISSING = "count_missing"


class FilterOp(StrEnum):
    EQ = "eq"
    NE = "ne"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    IN = "in"
    CONTAINS = "contains"


class Arithmetic(StrEnum):
    ADD = "add"
    SUBTRACT = "subtract"
    MULTIPLY = "multiply"
    DIVIDE = "divide"


class Direction(StrEnum):
    ASC = "asc"
    DESC = "desc"


class _Strict(BaseModel):
    """Base class: any field not declared below is rejected."""

    model_config = ConfigDict(extra="forbid")


class Measure(_Strict):
    agg: Aggregation
    column: str | None = None  # None is only valid for a plain row count
    arithmetic: Arithmetic | None = None  # combine `column` with `other_column` row by row, then aggregate
    other_column: str | None = None
    share: bool = False  # report each group's fraction of the total instead of the value
    alias: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")


class Filter(_Strict):
    column: str
    op: FilterOp
    value: Scalar | list[Scalar]


class OrderBy(_Strict):
    field: str
    direction: Direction = Direction.DESC


class QueryPlan(_Strict):
    measures: list[Measure] = Field(min_length=1, max_length=5)
    group_by: list[str] = Field(default_factory=list, max_length=3)
    filters: list[Filter] = Field(default_factory=list, max_length=10)
    order_by: OrderBy | None = None
    limit: int = Field(default=100, ge=1, le=1000)
import pytest
from pydantic import ValidationError

from app.analytics.plan import QueryPlan
from app.analytics.validator import PlanValidationError, validate_plan

SCHEMA = {
    "product": "categorical",
    "price": "numeric",
    "quantity": "numeric",
    "date": "datetime",
}


def make_plan(**overrides: object) -> QueryPlan:
    data: dict[str, object] = {
        "group_by": ["product"],
        "measures": [{"agg": "sum", "column": "price", "alias": "total_price"}],
        "order_by": {"field": "total_price", "direction": "desc"},
        "limit": 10,
    }
    data.update(overrides)
    return QueryPlan.model_validate(data)


def test_valid_plan_passes() -> None:
    validate_plan(make_plan(), SCHEMA)


def test_unknown_field_in_plan_is_rejected_by_schema() -> None:
    with pytest.raises(ValidationError):
        make_plan(sql="DROP TABLE users")


def test_unknown_column_is_rejected() -> None:
    plan = make_plan(group_by=["profit_margin"])

    with pytest.raises(PlanValidationError) as exc:
        validate_plan(plan, SCHEMA)

    assert "Unknown column 'profit_margin'" in exc.value.errors[0]


def test_sum_on_categorical_column_is_rejected() -> None:
    plan = make_plan(measures=[{"agg": "sum", "column": "product", "alias": "bad_sum"}], order_by=None)

    with pytest.raises(PlanValidationError):
        validate_plan(plan, SCHEMA)


def test_order_by_unknown_field_is_rejected() -> None:
    plan = make_plan(order_by={"field": "nonexistent", "direction": "asc"})

    with pytest.raises(PlanValidationError):
        validate_plan(plan, SCHEMA)


def test_string_value_on_numeric_filter_is_rejected() -> None:
    plan = make_plan(filters=[{"column": "price", "op": "gt", "value": "ten"}])

    with pytest.raises(PlanValidationError):
        validate_plan(plan, SCHEMA)


def test_boolean_value_on_numeric_filter_is_rejected() -> None:
    plan = make_plan(filters=[{"column": "price", "op": "gt", "value": True}])

    with pytest.raises(PlanValidationError):
        validate_plan(plan, SCHEMA)
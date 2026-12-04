import pandas as pd
import pytest

from app.analytics.executor import compile_plan, execute_plan
from app.analytics.plan import QueryPlan
from app.analytics.validator import PlanValidationError

DF = pd.DataFrame(
    {
        "product": ["Pen", "Pen", "Book", "Book", "Cap"],
        "price": [10.0, 20.0, 50.0, 30.0, 5.0],
        "quantity": [1, 2, 1, 3, 4],
    }
)

COUNT_ROWS = {"agg": "count", "alias": "n"}


def make_plan(**data: object) -> QueryPlan:
    return QueryPlan.model_validate(data)


def test_total_price_per_product_sorted() -> None:
    plan = make_plan(
        group_by=["product"],
        measures=[{"agg": "sum", "column": "price", "alias": "total"}],
        order_by={"field": "total", "direction": "desc"},
    )

    result = execute_plan(DF, plan)

    assert result["columns"] == ["product", "total"]
    assert result["rows"] == [["Book", 80.0], ["Pen", 30.0], ["Cap", 5.0]]


def test_count_rows_with_numeric_filter() -> None:
    plan = make_plan(measures=[COUNT_ROWS], filters=[{"column": "price", "op": "gt", "value": 10}])

    assert execute_plan(DF, plan)["rows"] == [[3]]


def test_average_without_grouping() -> None:
    plan = make_plan(measures=[{"agg": "avg", "column": "quantity", "alias": "avg_qty"}])

    assert execute_plan(DF, plan)["rows"][0][0] == pytest.approx(2.2)


def test_in_filter() -> None:
    plan = make_plan(measures=[COUNT_ROWS], filters=[{"column": "product", "op": "in", "value": ["Pen", "Cap"]}])

    assert execute_plan(DF, plan)["rows"] == [[3]]


def test_malicious_filter_value_stays_data() -> None:
    evil = "x'; DROP TABLE data; --"
    plan = make_plan(measures=[COUNT_ROWS], filters=[{"column": "product", "op": "eq", "value": evil}])

    sql, params = compile_plan(plan)

    assert "DROP" not in sql
    assert params == [evil]
    assert execute_plan(DF, plan)["rows"] == [[0]]


def test_invalid_plan_never_reaches_the_database() -> None:
    plan = make_plan(group_by=["profit_margin"], measures=[COUNT_ROWS])

    with pytest.raises(PlanValidationError):
        execute_plan(DF, plan)
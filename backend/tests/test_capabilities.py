import pandas as pd
import pytest

from app.analytics.executor import compile_plan, execute_plan
from app.analytics.plan import QueryPlan
from app.analytics.validator import PlanValidationError

DF = pd.DataFrame(
    {
        "kind": ["a", "a", "b", "b", "c"],
        "price": [10.0, 20.0, 5.0, None, 8.0],
        "qty": [1, 2, 3, 4, 0],
        "city": ["Pune", None, "Delhi", "Pune", None],
        "note": ["Refund policy", "refund steps", "Shipping", "RETURNS and refunds", None],
    }
)


def run(**data: object) -> dict[str, object]:
    return execute_plan(DF, QueryPlan.model_validate(data))


def rows_by_key(result: dict[str, object]) -> dict[str, object]:
    return {row[0]: row[1] for row in result["rows"]}  # type: ignore[attr-defined]


def rejected(**data: object) -> list[str]:
    with pytest.raises(PlanValidationError) as exc:
        run(**data)
    return exc.value.errors


def test_count_missing_counts_empty_values() -> None:
    result = run(measures=[{"agg": "count_missing", "column": "city", "alias": "no_city"}])

    assert result["rows"] == [[2]]


def test_count_missing_per_group() -> None:
    result = run(
        group_by=["kind"],
        measures=[{"agg": "count_missing", "column": "city", "alias": "no_city"}],
    )

    assert rows_by_key(result) == {"a": 1, "b": 0, "c": 1}


def test_count_missing_works_on_numeric_columns_too() -> None:
    result = run(measures=[{"agg": "count_missing", "column": "price", "alias": "no_price"}])

    assert result["rows"] == [[1]]


def test_count_missing_needs_a_column() -> None:
    errors = rejected(measures=[{"agg": "count_missing", "alias": "n"}])

    assert any("needs a column" in message for message in errors)


def test_median_ignores_missing_values() -> None:
    result = run(measures=[{"agg": "median", "column": "price", "alias": "median_price"}])

    assert result["rows"] == [[9.0]]  # prices 5, 8, 10, 20


def test_median_needs_a_numeric_column() -> None:
    errors = rejected(measures=[{"agg": "median", "column": "city", "alias": "m"}])

    assert any("needs a numeric column" in message for message in errors)


def test_share_of_row_counts() -> None:
    result = run(group_by=["kind"], measures=[{"agg": "count", "share": True, "alias": "share"}])

    shares = rows_by_key(result)
    assert shares["a"] == pytest.approx(0.4)
    assert shares["b"] == pytest.approx(0.4)
    assert shares["c"] == pytest.approx(0.2)


def test_share_of_a_sum() -> None:
    result = run(
        group_by=["kind"],
        measures=[{"agg": "sum", "column": "price", "share": True, "alias": "share"}],
    )

    shares = rows_by_key(result)
    assert shares["a"] == pytest.approx(30 / 43)
    assert sum(shares.values()) == pytest.approx(1.0)  # type: ignore[arg-type]


def test_share_is_taken_before_the_limit() -> None:
    result = run(
        group_by=["kind"],
        measures=[{"agg": "count", "share": True, "alias": "share"}],
        order_by={"field": "share", "direction": "desc"},
        limit=1,
    )

    assert result["row_count"] == 1
    assert result["rows"][0][1] == pytest.approx(0.4)  # type: ignore[index]


def test_share_needs_a_group_by() -> None:
    errors = rejected(measures=[{"agg": "count", "share": True, "alias": "share"}])

    assert any("needs at least one group_by" in message for message in errors)


def test_share_is_not_allowed_with_average() -> None:
    errors = rejected(
        group_by=["kind"],
        measures=[{"agg": "avg", "column": "price", "share": True, "alias": "share"}],
    )

    assert any("'share' works with sum or count" in message for message in errors)


def test_arithmetic_multiplies_two_columns_row_by_row() -> None:
    result = run(
        measures=[
            {"agg": "sum", "column": "price", "arithmetic": "multiply", "other_column": "qty", "alias": "revenue"}
        ]
    )

    assert result["rows"] == [[65.0]]  # 10*1 + 20*2 + 5*3 + 8*0; the row with no price is ignored


def test_arithmetic_divide_by_zero_gives_missing_not_an_error() -> None:
    result = run(
        measures=[{"agg": "avg", "column": "price", "arithmetic": "divide", "other_column": "qty", "alias": "ratio"}]
    )

    assert result["rows"][0][0] == pytest.approx((10 + 10 + 5 / 3) / 3)  # type: ignore[index]


def test_arithmetic_needs_both_fields() -> None:
    errors = rejected(measures=[{"agg": "sum", "column": "price", "arithmetic": "multiply", "alias": "x"}])

    assert any("needs both 'arithmetic' and 'other_column'" in message for message in errors)


def test_arithmetic_rejects_text_columns() -> None:
    errors = rejected(
        measures=[{"agg": "sum", "column": "price", "arithmetic": "add", "other_column": "city", "alias": "x"}]
    )

    assert any("'city' must be numeric" in message for message in errors)


def test_arithmetic_rejects_unknown_columns() -> None:
    errors = rejected(
        measures=[{"agg": "sum", "column": "price", "arithmetic": "add", "other_column": "tax", "alias": "x"}]
    )

    assert any("Unknown column 'tax'" in message for message in errors)


def test_arithmetic_is_not_allowed_with_count() -> None:
    errors = rejected(
        measures=[{"agg": "count", "column": "price", "arithmetic": "add", "other_column": "qty", "alias": "x"}]
    )

    assert any("cannot be combined with arithmetic" in message for message in errors)


def test_contains_ignores_case() -> None:
    result = run(
        measures=[{"agg": "count", "alias": "n"}],
        filters=[{"column": "note", "op": "contains", "value": "refund"}],
    )

    assert result["rows"] == [[3]]


def test_contains_treats_percent_and_underscore_literally() -> None:
    df = pd.DataFrame({"t": ["100% sure", "sure", "a_b", "axb"]})
    plan = QueryPlan.model_validate(
        {"measures": [{"agg": "count", "alias": "n"}], "filters": [{"column": "t", "op": "contains", "value": "%"}]}
    )
    underscore = QueryPlan.model_validate(
        {"measures": [{"agg": "count", "alias": "n"}], "filters": [{"column": "t", "op": "contains", "value": "_"}]}
    )

    assert execute_plan(df, plan)["rows"] == [[1]]
    assert execute_plan(df, underscore)["rows"] == [[1]]


def test_contains_value_travels_as_a_parameter() -> None:
    evil = "x'); DROP TABLE data; --"
    plan = QueryPlan.model_validate(
        {"measures": [{"agg": "count", "alias": "n"}], "filters": [{"column": "note", "op": "contains", "value": evil}]}
    )

    sql, params = compile_plan(plan)

    assert "DROP" not in sql
    assert params == [evil]
    assert execute_plan(DF, plan)["rows"] == [[0]]


def test_contains_only_works_on_text_columns() -> None:
    errors = rejected(
        measures=[{"agg": "count", "alias": "n"}],
        filters=[{"column": "price", "op": "contains", "value": "1"}],
    )

    assert any("needs a text column" in message for message in errors)


def test_contains_rejects_an_empty_value() -> None:
    errors = rejected(
        measures=[{"agg": "count", "alias": "n"}],
        filters=[{"column": "note", "op": "contains", "value": "  "}],
    )

    assert any("non-empty text value" in message for message in errors)
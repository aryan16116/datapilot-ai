import pandas as pd

from app.ml.isolation import MIN_ROWS, detect_isolation_forest


def make_table() -> pd.DataFrame:
    x = [10.0 + (i % 5) for i in range(60)]
    y = [20.0 + (i % 7) for i in range(60)]
    x[29] = 500.0
    y[29] = -300.0
    return pd.DataFrame({"x": x, "y": y})


def test_most_unusual_row_comes_first_with_its_driving_columns() -> None:
    result = detect_isolation_forest(make_table())

    top = result["flags"][0]
    assert top["row"] == 30
    assert {column["column"] for column in top["top_columns"]} == {"x", "y"}


def test_flags_the_top_fraction_of_rows() -> None:
    result = detect_isolation_forest(make_table())

    assert result["flag_count"] == 3  # 5% of 60 rows
    assert result["columns_used"] == ["x", "y"]


def test_missing_values_do_not_break_scoring() -> None:
    table = make_table()
    table.loc[5, "x"] = float("nan")

    result = detect_isolation_forest(table)

    assert result["flags"][0]["row"] == 30


def test_too_few_rows_are_skipped() -> None:
    result = detect_isolation_forest(pd.DataFrame({"x": list(range(MIN_ROWS - 1))}))

    assert result["skipped"] == f"fewer than {MIN_ROWS} rows"
    assert result["flags"] == []


def test_tables_without_usable_numeric_columns_are_skipped() -> None:
    result = detect_isolation_forest(pd.DataFrame({"name": [f"a{i}" for i in range(30)]}))

    assert result["skipped"] == "no numeric column with enough varying values"


def test_results_are_repeatable() -> None:
    first = detect_isolation_forest(make_table())
    second = detect_isolation_forest(make_table())

    assert [flag["row"] for flag in first["flags"]] == [flag["row"] for flag in second["flags"]]
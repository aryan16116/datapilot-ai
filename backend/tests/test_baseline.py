import pandas as pd

from app.ml.baseline import MIN_VALUES, detect_iqr_outliers


def test_flags_an_obvious_outlier_with_its_row_number() -> None:
    df = pd.DataFrame({"x": [10, 11, 12, 10, 11, 12, 10, 11, 12, 500]})

    result = detect_iqr_outliers(df)

    assert result["flag_count"] == 1
    flag = result["flags"][0]
    assert (flag["row"], flag["column"], flag["value"]) == (10, "x", 500.0)


def test_ordinary_data_flags_nothing_and_carries_the_disclaimer() -> None:
    df = pd.DataFrame({"x": list(range(10, 20))})

    result = detect_iqr_outliers(df)

    assert result["flag_count"] == 0
    assert "not confirmed errors" in result["disclaimer"]


def test_missing_values_are_ignored() -> None:
    df = pd.DataFrame({"x": [10, 11, 12, 10, 11, 12, 10, None, 12, 500]})

    result = detect_iqr_outliers(df)

    assert result["flag_count"] == 1
    assert result["flags"][0]["row"] == 10


def test_text_and_boolean_columns_are_skipped() -> None:
    df = pd.DataFrame({"name": [f"n{i}" for i in range(10)], "ok": [True, False] * 5})

    assert detect_iqr_outliers(df)["columns"] == []


def test_columns_with_too_few_values_are_not_checked() -> None:
    df = pd.DataFrame({"x": [1, 2, 3]})

    column = detect_iqr_outliers(df)["columns"][0]

    assert column["checked"] is False
    assert str(MIN_VALUES) in column["reason"]


def test_constant_columns_are_not_checked() -> None:
    df = pd.DataFrame({"x": [5] * 10})

    result = detect_iqr_outliers(df)

    assert result["columns"][0]["checked"] is False
    assert result["flag_count"] == 0
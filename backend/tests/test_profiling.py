import pandas as pd

from app.profiling.profile import profile_dataframe


def test_profile_counts_rows_missing_and_duplicates() -> None:
    df = pd.DataFrame(
        {
            "product": ["Pen", "Pen", "Book", None],
            "price": [10.0, 10.0, 50.0, None],
        }
    )

    result = profile_dataframe(df)

    assert result["row_count"] == 4
    assert result["column_count"] == 2
    assert result["duplicate_rows"] == 1

    product = next(c for c in result["columns"] if c["name"] == "product")
    assert product["kind"] == "categorical"
    assert product["missing_count"] == 1
    assert product["top_values"][0] == {"value": "Pen", "count": 2}


def test_profile_numeric_statistics() -> None:
    df = pd.DataFrame({"price": [10.0, 20.0, 30.0]})

    result = profile_dataframe(df)

    price = result["columns"][0]
    assert price["kind"] == "numeric"
    assert price["stats"]["min"] == 10.0
    assert price["stats"]["max"] == 30.0
    assert price["stats"]["mean"] == 20.0
    assert price["stats"]["median"] == 20.0
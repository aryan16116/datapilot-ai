from typing import Any

import pandas as pd
from pandas.api import types as ptypes

TOP_VALUES_LIMIT = 5


def _infer_kind(series: pd.Series) -> str:
    # Booleans count as numeric in pandas, so check them first.
    if ptypes.is_bool_dtype(series):
        return "boolean"
    if ptypes.is_numeric_dtype(series):
        return "numeric"
    if ptypes.is_datetime64_any_dtype(series):
        return "datetime"
    return "categorical"


def _number(value: Any) -> float | None:
    """Convert to a JSON-safe float. NaN becomes None."""
    return None if pd.isna(value) else float(value)


def profile_dataframe(df: pd.DataFrame) -> dict[str, Any]:
    row_count = len(df)
    columns: list[dict[str, Any]] = []

    for name in df.columns:
        series = df[name]
        kind = _infer_kind(series)
        missing = int(series.isna().sum())

        column: dict[str, Any] = {
            "name": str(name),
            "kind": kind,
            "missing_count": missing,
            "missing_pct": round(missing / row_count * 100, 2) if row_count else 0.0,
            "distinct_count": int(series.nunique(dropna=True)),
        }

        if kind == "numeric":
            column["stats"] = {
                "min": _number(series.min()),
                "max": _number(series.max()),
                "mean": _number(series.mean()),
                "median": _number(series.median()),
                "std": _number(series.std()),
            }
        elif kind == "categorical":
            counts = series.value_counts(dropna=True).head(TOP_VALUES_LIMIT)
            column["top_values"] = [{"value": str(value), "count": int(count)} for value, count in counts.items()]

        columns.append(column)

    return {
        "row_count": row_count,
        "column_count": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "columns": columns,
    }
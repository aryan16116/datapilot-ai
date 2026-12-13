from typing import Any

import pandas as pd
from pandas.api import types as ptypes

IQR_MULTIPLIER = 1.5
MIN_VALUES = 8
MAX_FLAGS = 200

DISCLAIMER = (
    "Flagged values are statistically unusual compared with the rest of their column. "
    "They are not confirmed errors or fraud; a person needs to check them."
)


def _is_numeric(series: pd.Series) -> bool:
    return ptypes.is_numeric_dtype(series) and not ptypes.is_bool_dtype(series)


def detect_iqr_outliers(df: pd.DataFrame, multiplier: float = IQR_MULTIPLIER) -> dict[str, Any]:
    """Flag values far outside the middle half of their column (the interquartile range rule).

    Each numeric column is judged on its own. Row numbers are 1-based and count data rows only.
    """
    columns: list[dict[str, Any]] = []
    flags: list[dict[str, Any]] = []
    flag_count = 0

    for name in df.columns:
        series = df[name]
        if not _is_numeric(series):
            continue
        values = series.dropna()
        if len(values) < MIN_VALUES:
            columns.append({"column": str(name), "checked": False, "reason": f"fewer than {MIN_VALUES} values"})
            continue

        q1 = float(values.quantile(0.25))
        q3 = float(values.quantile(0.75))
        spread = q3 - q1
        if spread == 0:
            reason = "the middle half of the values is identical"
            columns.append({"column": str(name), "checked": False, "reason": reason})
            continue

        lower = q1 - multiplier * spread
        upper = q3 + multiplier * spread
        positions = ((series < lower) | (series > upper)).to_numpy().nonzero()[0]
        columns.append(
            {
                "column": str(name),
                "checked": True,
                "lower": lower,
                "upper": upper,
                "flagged_count": len(positions),
            }
        )
        for position in positions:
            flag_count += 1
            if len(flags) < MAX_FLAGS:
                flags.append(
                    {
                        "row": int(position) + 1,
                        "column": str(name),
                        "value": float(series.iloc[position]),
                        "lower": lower,
                        "upper": upper,
                    }
                )

    return {
        "method": "iqr",
        "multiplier": multiplier,
        "columns": columns,
        "flags": flags,
        "flag_count": flag_count,
        "truncated": flag_count > len(flags),
        "disclaimer": DISCLAIMER,
    }
from typing import Any

import numpy as np
import pandas as pd
from pandas.api import types as ptypes
from sklearn.ensemble import IsolationForest

MIN_ROWS = 20
MIN_VALUES = 8
TOP_FRACTION = 0.05
N_ESTIMATORS = 200
RANDOM_STATE = 0
TOP_COLUMNS = 2

DISCLAIMER = (
    "Flagged rows are statistically unusual compared with the rest of the table. "
    "They are not confirmed errors or fraud; a person needs to check them."
)


def _usable_columns(df: pd.DataFrame) -> list[str]:
    usable: list[str] = []
    for name in df.columns:
        series = df[name]
        if not ptypes.is_numeric_dtype(series) or ptypes.is_bool_dtype(series):
            continue
        values = series.dropna()
        if len(values) >= MIN_VALUES and values.nunique() > 1:
            usable.append(str(name))
    return usable


def detect_isolation_forest(df: pd.DataFrame, top_fraction: float = TOP_FRACTION) -> dict[str, Any]:
    """Score every row and return the most unusual ones (the top fraction), most unusual first.

    Missing numbers are replaced by the column median before scoring. Row numbers are 1-based.
    The score is higher for more unusual rows. `top_columns` shows where each row differs most;
    it is an approximation, not the model's internal reasoning.
    """
    result: dict[str, Any] = {
        "method": "isolation_forest",
        "top_fraction": top_fraction,
        "columns_used": [],
        "rows_scored": len(df),
        "flags": [],
        "flag_count": 0,
        "skipped": None,
        "disclaimer": DISCLAIMER,
    }
    columns = _usable_columns(df)
    if not columns:
        result["skipped"] = "no numeric column with enough varying values"
        return result
    if len(df) < MIN_ROWS:
        result["skipped"] = f"fewer than {MIN_ROWS} rows"
        return result

    data = df[columns].astype(float)
    filled = data.fillna(data.median())
    model = IsolationForest(n_estimators=N_ESTIMATORS, random_state=RANDOM_STATE)
    model.fit(filled)
    scores = -model.score_samples(filled)  # higher = more unusual
    top_n = max(1, round(len(df) * top_fraction))
    order = np.argsort(scores)[::-1][:top_n]

    spread = filled.std(ddof=0).replace(0, 1)
    z = (filled - filled.mean()) / spread

    flags: list[dict[str, Any]] = []
    for position in order:
        biggest = z.iloc[position].abs().sort_values(ascending=False).head(TOP_COLUMNS)
        top_columns = []
        for name in biggest.index:
            value = data.iloc[position][name]
            top_columns.append(
                {
                    "column": str(name),
                    "value": None if pd.isna(value) else float(value),
                    "z": float(z.iloc[position][name]),
                }
            )
        flags.append({"row": int(position) + 1, "score": float(scores[position]), "top_columns": top_columns})

    result["columns_used"] = columns
    result["flags"] = flags
    result["flag_count"] = len(flags)
    return result
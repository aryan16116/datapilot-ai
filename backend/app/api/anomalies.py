import uuid
from typing import Any, Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.datasets import _get_owned_dataset, _load_dataframe
from app.api.deps import get_current_user
from app.db import get_db
from app.ml.baseline import detect_iqr_outliers
from app.ml.isolation import detect_isolation_forest
from app.models import User

router = APIRouter(prefix="/api/v1/datasets", tags=["anomalies"])


@router.get("/{dataset_id}/anomalies")
def get_anomalies(
    dataset_id: uuid.UUID,
    method: Literal["iqr", "isolation_forest"] = "iqr",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    dataset = _get_owned_dataset(db, dataset_id, current_user)
    df = _load_dataframe(dataset)
    if method == "isolation_forest":
        return detect_isolation_forest(df)
    return detect_iqr_outliers(df)
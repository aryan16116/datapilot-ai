import csv
import io
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.deps import get_plan_provider
from app.ai.planner import answer_question
from app.ai.provider import PlanProvider
from app.analytics.executor import execute_plan
from app.analytics.plan import QueryPlan
from app.analytics.validator import PlanValidationError
from app.api.deps import get_current_user
from app.api.limits import limit_asks
from app.config import get_settings
from app.db import get_db
from app.models import Dataset, QueryRun, User
from app.profiling.profile import profile_dataframe

router = APIRouter(prefix="/api/v1/datasets", tags=["datasets"])

STORAGE_DIR = Path(__file__).resolve().parents[2] / "storage" / "datasets"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
HISTORY_LIMIT = 50


class DatasetResponse(BaseModel):
    id: uuid.UUID
    original_filename: str
    size_bytes: int
    created_at: datetime


class QueryRunResponse(BaseModel):
    id: uuid.UUID
    question: str
    status: str
    plan_json: dict[str, Any] | None
    row_count: int | None
    latency_ms: int
    message: str | None
    created_at: datetime


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


def _validate_csv(content: bytes) -> None:
    """Raise HTTP 400 unless content is non-empty UTF-8 text with a header and one data row."""
    if not content.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File is empty")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File must be UTF-8 encoded text") from None

    try:
        rows = csv.reader(io.StringIO(text))
        header = next(rows, None)
        first_row = next(rows, None)
    except csv.Error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File is not valid CSV") from None

    if not header or not any(cell.strip() for cell in header):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "CSV has no header row")
    if first_row is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "CSV has no data rows")


def _get_owned_dataset(db: Session, dataset_id: uuid.UUID, user: User) -> Dataset:
    """Return the dataset only if it belongs to the user; otherwise 404 (never reveal existence)."""
    query = select(Dataset).where(Dataset.id == dataset_id, Dataset.owner_id == user.id)
    dataset = db.scalar(query)
    if dataset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dataset not found")
    return dataset


def _stored_file(dataset: Dataset) -> Path | None:
    """Turn the stored relative path into a real path, or None if it would leave the storage folder."""
    root = STORAGE_DIR.resolve()
    path = (STORAGE_DIR / dataset.storage_path).resolve()
    return path if path.is_relative_to(root) else None


def _load_dataframe(dataset: Dataset) -> pd.DataFrame:
    path = _stored_file(dataset)
    if path is None or not path.is_file():
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "The stored file for this dataset is missing. Please upload it again.",
        )
    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except (pd.errors.ParserError, pd.errors.EmptyDataError, ValueError):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "File could not be parsed as CSV") from None


@router.post("", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dataset:
    original_name = Path(file.filename or "").name
    if not original_name.lower().endswith(".csv"):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only .csv files are supported")

    content = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File exceeds the 25 MB limit")
    _validate_csv(content)

    dataset_id = uuid.uuid4()
    user_dir = STORAGE_DIR / str(current_user.id)
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_file = user_dir / f"{dataset_id}.csv"
    stored_file.write_bytes(content)

    dataset = Dataset(
        id=dataset_id,
        owner_id=current_user.id,
        original_filename=original_name[:255],
        # Relative to the storage folder, so the same record works on any machine.
        storage_path=stored_file.relative_to(STORAGE_DIR).as_posix(),
        size_bytes=len(content),
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    return dataset


@router.get("", response_model=list[DatasetResponse])
def list_datasets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Dataset]:
    # The owner filter is what isolates one user's data from another's.
    query = select(Dataset).where(Dataset.owner_id == current_user.id).order_by(Dataset.created_at.desc())
    return list(db.scalars(query))


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(
    dataset_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dataset:
    return _get_owned_dataset(db, dataset_id, current_user)


@router.get("/{dataset_id}/profile")
def get_dataset_profile(
    dataset_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    dataset = _get_owned_dataset(db, dataset_id, current_user)
    return profile_dataframe(_load_dataframe(dataset))


@router.post("/{dataset_id}/query")
def run_query(
    dataset_id: uuid.UUID,
    plan: QueryPlan,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    dataset = _get_owned_dataset(db, dataset_id, current_user)
    df = _load_dataframe(dataset)
    try:
        return execute_plan(df, plan)
    except PlanValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.errors) from None


@router.post("/{dataset_id}/ask", dependencies=[Depends(limit_asks)])
def ask_question(
    dataset_id: uuid.UUID,
    payload: AskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    provider: PlanProvider = Depends(get_plan_provider),
) -> dict[str, Any]:
    dataset = _get_owned_dataset(db, dataset_id, current_user)
    df = _load_dataframe(dataset)

    started = time.perf_counter()
    result = answer_question(
        df, payload.question, provider, include_value_hints=get_settings().send_value_hints
    )
    latency_ms = int((time.perf_counter() - started) * 1000)

    # History keeps the question, plan and outcome, never the result rows.
    message = result.get("message") or "; ".join(result.get("errors", []))
    db.add(
        QueryRun(
            user_id=current_user.id,
            dataset_id=dataset.id,
            question=payload.question,
            status=result["status"],
            plan_json=result.get("plan"),
            row_count=result.get("row_count"),
            latency_ms=latency_ms,
            message=message[:500] or None,
        )
    )
    db.commit()
    return result


@router.get("/{dataset_id}/history", response_model=list[QueryRunResponse])
def get_history(
    dataset_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[QueryRun]:
    dataset = _get_owned_dataset(db, dataset_id, current_user)
    query = (
        select(QueryRun)
        .where(QueryRun.dataset_id == dataset.id, QueryRun.user_id == current_user.id)
        .order_by(QueryRun.created_at.desc())
        .limit(HISTORY_LIMIT)
    )
    return list(db.scalars(query))


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    dataset = _get_owned_dataset(db, dataset_id, current_user)
    stored_path = _stored_file(dataset)
    db.delete(dataset)  # the database removes this dataset's saved questions along with it
    db.commit()
    # Remove the file only after the record is gone, and only if it lies inside our storage folder.
    if stored_path is not None:
        stored_path.unlink(missing_ok=True)
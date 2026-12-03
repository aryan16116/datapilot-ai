import csv
import io
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.models import Dataset, User

router = APIRouter(prefix="/api/v1/datasets", tags=["datasets"])

STORAGE_DIR = Path(__file__).resolve().parents[2] / "storage" / "datasets"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024


class DatasetResponse(BaseModel):
    id: uuid.UUID
    original_filename: str
    size_bytes: int
    created_at: datetime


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
        storage_path=str(stored_file),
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
    query = select(Dataset).where(Dataset.id == dataset_id, Dataset.owner_id == current_user.id)
    dataset = db.scalar(query)
    if dataset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dataset not found")
    return dataset
def test_user_cannot_read_another_users_dataset() -> None:
    owner = auth_headers()
    intruder = auth_headers()

    upload = client.post(
        "/api/v1/datasets",
        files={"file": ("private.csv", VALID_CSV, "text/csv")},
        headers=owner,
    )
    dataset_id = upload.json()["id"]

    assert client.get(f"/api/v1/datasets/{dataset_id}", headers=owner).status_code == 200
    assert client.get(f"/api/v1/datasets/{dataset_id}", headers=intruder).status_code == 404


def test_dataset_list_only_shows_own_datasets() -> None:
    owner = auth_headers()
    other = auth_headers()

    upload = client.post(
        "/api/v1/datasets",
        files={"file": ("mine.csv", VALID_CSV, "text/csv")},
        headers=owner,
    )
    dataset_id = upload.json()["id"]

    owner_ids = [d["id"] for d in client.get("/api/v1/datasets", headers=owner).json()]
    other_ids = [d["id"] for d in client.get("/api/v1/datasets", headers=other).json()]

    assert dataset_id in owner_ids
    assert dataset_id not in other_ids
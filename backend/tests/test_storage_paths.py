import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import Dataset

client = TestClient(app)

CSV = b"product,price\nPen,10\nBook,50\n"


def auth_headers() -> dict[str, str]:
    email = f"{uuid.uuid4().hex}@example.com"
    password = "a-strong-password-123"
    client.post("/api/v1/auth/register", json={"email": email, "password": password})
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def upload(headers: dict[str, str]) -> str:
    response = client.post(
        "/api/v1/datasets",
        files={"file": ("sales.csv", CSV, "text/csv")},
        headers=headers,
    )
    return response.json()["id"]


def stored_path_in_db(dataset_id: str) -> str:
    with SessionLocal() as db:
        dataset = db.scalar(select(Dataset).where(Dataset.id == uuid.UUID(dataset_id)))
        assert dataset is not None
        return dataset.storage_path


def set_stored_path(dataset_id: str, value: str) -> None:
    with SessionLocal() as db:
        dataset = db.scalar(select(Dataset).where(Dataset.id == uuid.UUID(dataset_id)))
        assert dataset is not None
        dataset.storage_path = value
        db.commit()


def test_the_stored_path_is_relative_and_portable() -> None:
    dataset_id = upload(auth_headers())

    stored = stored_path_in_db(dataset_id)

    assert not Path(stored).is_absolute()
    assert "\\" not in stored
    assert stored.endswith(f"{dataset_id}.csv")


def test_a_path_that_points_outside_storage_is_treated_as_missing(tmp_path: Path) -> None:
    (tmp_path / "outside.csv").write_bytes(b"a,b\n1,2\n")
    headers = auth_headers()
    dataset_id = upload(headers)
    set_stored_path(dataset_id, "../outside.csv")

    response = client.get(f"/api/v1/datasets/{dataset_id}/profile", headers=headers)

    assert response.status_code == 404


def test_deleting_never_removes_a_file_outside_storage(tmp_path: Path) -> None:
    outside = tmp_path / "outside.csv"
    outside.write_bytes(b"a,b\n1,2\n")
    headers = auth_headers()
    dataset_id = upload(headers)
    set_stored_path(dataset_id, "../outside.csv")

    response = client.delete(f"/api/v1/datasets/{dataset_id}", headers=headers)

    assert response.status_code == 204
    assert outside.exists()
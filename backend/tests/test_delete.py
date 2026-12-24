import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.ai.deps import get_plan_provider
from app.ai.fake import FakeProvider
from app.db import SessionLocal
from app.main import app
from app.models import QueryRun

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


def count_runs(dataset_id: str) -> int:
    with SessionLocal() as db:
        query = select(func.count()).select_from(QueryRun).where(QueryRun.dataset_id == uuid.UUID(dataset_id))
        return db.scalar(query) or 0


def test_deleting_a_dataset_removes_it_and_its_file(tmp_path: Path) -> None:
    headers = auth_headers()
    dataset_id = upload(headers)
    stored = list((tmp_path / "datasets").rglob("*.csv"))
    assert len(stored) == 1

    response = client.delete(f"/api/v1/datasets/{dataset_id}", headers=headers)

    assert response.status_code == 204
    assert client.get(f"/api/v1/datasets/{dataset_id}", headers=headers).status_code == 404
    assert not stored[0].exists()


def test_deleting_a_dataset_removes_its_question_history() -> None:
    headers = auth_headers()
    dataset_id = upload(headers)
    app.dependency_overrides[get_plan_provider] = lambda: FakeProvider()
    try:
        client.post(
            f"/api/v1/datasets/{dataset_id}/ask",
            json={"question": "how many rows"},
            headers=headers,
        )
    finally:
        app.dependency_overrides.clear()
    assert count_runs(dataset_id) == 1

    client.delete(f"/api/v1/datasets/{dataset_id}", headers=headers)

    assert count_runs(dataset_id) == 0


def test_another_user_cannot_delete_a_dataset() -> None:
    owner = auth_headers()
    intruder = auth_headers()
    dataset_id = upload(owner)

    response = client.delete(f"/api/v1/datasets/{dataset_id}", headers=intruder)

    assert response.status_code == 404
    assert client.get(f"/api/v1/datasets/{dataset_id}", headers=owner).status_code == 200


def test_deleting_twice_gives_not_found() -> None:
    headers = auth_headers()
    dataset_id = upload(headers)
    client.delete(f"/api/v1/datasets/{dataset_id}", headers=headers)

    assert client.delete(f"/api/v1/datasets/{dataset_id}", headers=headers).status_code == 404


def test_deleting_requires_authentication() -> None:
    response = client.delete(f"/api/v1/datasets/{uuid.uuid4()}")

    assert response.status_code in (401, 403)
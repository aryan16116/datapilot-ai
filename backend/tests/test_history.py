import uuid
from typing import Any

from fastapi.testclient import TestClient

from app.ai.deps import get_plan_provider
from app.ai.fake import FakeProvider
from app.main import app

client = TestClient(app)

CSV = b"product,price,quantity\nPen,10,5\nBook,50,2\n"
COUNT_PLAN = {"status": "plan", "plan": {"measures": [{"agg": "count", "alias": "n"}]}}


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


def ask(dataset_id: str, question: str, headers: dict[str, str], provider: FakeProvider) -> Any:
    app.dependency_overrides[get_plan_provider] = lambda: provider
    try:
        return client.post(f"/api/v1/datasets/{dataset_id}/ask", json={"question": question}, headers=headers)
    finally:
        app.dependency_overrides.clear()


def test_asked_questions_are_saved_to_history() -> None:
    headers = auth_headers()
    dataset_id = upload(headers)
    ask(dataset_id, "how many rows", headers, FakeProvider({"how many rows": COUNT_PLAN}))
    ask(dataset_id, "what is the weather", headers, FakeProvider())

    response = client.get(f"/api/v1/datasets/{dataset_id}/history", headers=headers)

    assert response.status_code == 200
    runs = response.json()
    assert [run["status"] for run in runs] == ["unsupported", "ok"]  # newest first
    ok_run = runs[1]
    assert ok_run["question"] == "how many rows"
    assert ok_run["row_count"] == 1
    assert ok_run["plan_json"]["measures"][0]["alias"] == "n"
    assert ok_run["latency_ms"] >= 0


def test_history_of_another_users_dataset_is_not_found() -> None:
    owner = auth_headers()
    intruder = auth_headers()
    dataset_id = upload(owner)
    ask(dataset_id, "how many rows", owner, FakeProvider({"how many rows": COUNT_PLAN}))

    response = client.get(f"/api/v1/datasets/{dataset_id}/history", headers=intruder)

    assert response.status_code == 404


def test_history_requires_authentication() -> None:
    response = client.get(f"/api/v1/datasets/{uuid.uuid4()}/history")

    assert response.status_code in (401, 403)
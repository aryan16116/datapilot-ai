import uuid
from typing import Any

from fastapi.testclient import TestClient

from app.ai.deps import get_plan_provider
from app.ai.fake import FakeProvider
from app.main import app

client = TestClient(app)

CSV = b"product,price,quantity\nPen,10,5\nBook,50,2\n"

TOTAL_PRICE_PLAN = {
    "status": "plan",
    "plan": {
        "group_by": ["product"],
        "measures": [{"agg": "sum", "column": "price", "alias": "total"}],
        "order_by": {"field": "total", "direction": "desc"},
    },
}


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


def ask(dataset_id: str, question: str, headers: dict[str, str], provider: FakeProvider | None = None) -> Any:
    if provider is not None:
        app.dependency_overrides[get_plan_provider] = lambda: provider
    try:
        return client.post(f"/api/v1/datasets/{dataset_id}/ask", json={"question": question}, headers=headers)
    finally:
        app.dependency_overrides.clear()


def test_ask_returns_computed_answer() -> None:
    headers = auth_headers()
    dataset_id = upload(headers)
    provider = FakeProvider({"total price per product": TOTAL_PRICE_PLAN})

    response = ask(dataset_id, "total price per product", headers, provider)

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["rows"] == [["Book", 50], ["Pen", 10]]


def test_ask_without_a_configured_provider_says_so() -> None:
    headers = auth_headers()
    dataset_id = upload(headers)

    response = ask(dataset_id, "total price per product", headers)

    assert response.status_code == 200
    assert response.json()["status"] == "unsupported"


def test_ask_on_another_users_dataset_is_not_found() -> None:
    owner = auth_headers()
    intruder = auth_headers()
    dataset_id = upload(owner)

    response = ask(dataset_id, "total price per product", intruder, FakeProvider())

    assert response.status_code == 404


def test_ask_requires_authentication() -> None:
    response = client.post(f"/api/v1/datasets/{uuid.uuid4()}/ask", json={"question": "anything"})

    assert response.status_code in (401, 403)


def test_ask_rejects_too_short_question() -> None:
    headers = auth_headers()
    dataset_id = upload(headers)

    response = ask(dataset_id, "hi", headers, FakeProvider())

    assert response.status_code == 422
import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.ai.deps import get_plan_provider
from app.ai.fake import FakeProvider
from app.main import app
from app.ratelimit import RateLimiter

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


def ask(dataset_id: str, headers: dict[str, str]) -> Any:
    app.dependency_overrides[get_plan_provider] = lambda: FakeProvider()
    try:
        return client.post(
            f"/api/v1/datasets/{dataset_id}/ask",
            json={"question": "how many rows"},
            headers=headers,
        )
    finally:
        app.dependency_overrides.clear()


def test_questions_beyond_the_limit_get_429_with_retry_after(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.api.limits.ask_limiter", RateLimiter(max_calls=2, window_seconds=60))
    headers = auth_headers()
    dataset_id = upload(headers)

    statuses = [ask(dataset_id, headers).status_code for _ in range(3)]
    blocked = ask(dataset_id, headers)

    assert statuses == [200, 200, 429]
    assert int(blocked.headers["retry-after"]) >= 1


def test_the_limit_is_per_user(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.api.limits.ask_limiter", RateLimiter(max_calls=1, window_seconds=60))
    first, second = auth_headers(), auth_headers()
    first_id, second_id = upload(first), upload(second)

    assert ask(first_id, first).status_code == 200
    assert ask(first_id, first).status_code == 429
    assert ask(second_id, second).status_code == 200


def test_repeated_sign_in_attempts_get_429(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.api.limits.login_limiter", RateLimiter(max_calls=2, window_seconds=60))
    email = f"{uuid.uuid4().hex}@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "a-strong-password-123"})

    attempts = [
        client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-password-123"}).status_code
        for _ in range(3)
    ]

    assert attempts == [401, 401, 429]
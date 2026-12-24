import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.ai.deps import get_plan_provider
from app.ai.fake import FakeProvider
from app.config import get_settings
from app.main import app

client = TestClient(app)

CSV = b"product,price\nPen,10\nBook,50\n"


def auth_headers() -> dict[str, str]:
    email = f"{uuid.uuid4().hex}@example.com"
    password = "a-strong-password-123"
    client.post("/api/v1/auth/register", json={"email": email, "password": password})
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def ask_with(provider: FakeProvider) -> None:
    headers = auth_headers()
    upload = client.post(
        "/api/v1/datasets",
        files={"file": ("sales.csv", CSV, "text/csv")},
        headers=headers,
    )
    app.dependency_overrides[get_plan_provider] = lambda: provider
    try:
        client.post(
            f"/api/v1/datasets/{upload.json()['id']}/ask",
            json={"question": "how many rows"},
            headers=headers,
        )
    finally:
        app.dependency_overrides.clear()


def test_a_path_in_the_filename_is_not_used_for_storage(tmp_path: Path) -> None:
    response = client.post(
        "/api/v1/datasets",
        files={"file": ("../../evil.csv", b"a,b\n1,2\n", "text/csv")},
        headers=auth_headers(),
    )

    assert response.status_code == 201
    assert response.json()["original_filename"] == "evil.csv"
    stored = [path for path in (tmp_path / "datasets").rglob("*") if path.is_file()]
    assert len(stored) == 1
    uuid.UUID(stored[0].stem)  # the stored name is a generated UUID, not the user's text
    assert not (tmp_path.parent / "evil.csv").exists()


def test_example_values_are_sent_to_the_provider_by_default() -> None:
    provider = FakeProvider()

    ask_with(provider)

    assert provider.hints == [{"product": ["Pen", "Book"]}]


def test_example_values_can_be_switched_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SEND_VALUE_HINTS", "false")
    get_settings.cache_clear()
    provider = FakeProvider()

    ask_with(provider)

    assert provider.hints == [None]
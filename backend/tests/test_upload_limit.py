import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def auth_headers() -> dict[str, str]:
    email = f"{uuid.uuid4().hex}@example.com"
    password = "a-strong-password-123"
    client.post("/api/v1/auth/register", json={"email": email, "password": password})
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_upload_over_the_size_limit_is_rejected(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr("app.api.datasets.MAX_UPLOAD_BYTES", 50)
    too_big = b"a,b\n" + b"1,2\n" * 50

    response = client.post(
        "/api/v1/datasets",
        files={"file": ("big.csv", too_big, "text/csv")},
        headers=auth_headers(),
    )

    assert response.status_code == 413
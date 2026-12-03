from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import User

client = TestClient(app)


def test_register_stores_hash_not_plain_password() -> None:
    email = "hash.check@example.com"
    password = "correct-horse-battery"

    response = client.post("/api/v1/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201
    assert "password" not in response.json()

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        assert user is not None
        assert user.password_hash != password
        assert user.password_hash.startswith("$argon2")


def test_duplicate_email_is_rejected() -> None:
    email = "duplicate@example.com"
    payload = {"email": email, "password": "another-strong-pass"}

    client.post("/api/v1/auth/register", json=payload)
    second = client.post("/api/v1/auth/register", json=payload)

    assert second.status_code == 409
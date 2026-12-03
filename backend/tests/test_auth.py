from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import User

client = TestClient(app)


def test_register_stores_hash_not_plain_password() -> None:
    email = "hash.check@example.com"
    password = "correct-horse-battery"
    with SessionLocal() as db:
        db.query(User).filter(User.email == email).delete()
        db.commit()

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


def test_login_returns_token_for_correct_password() -> None:
    email = "login.ok@example.com"
    password = "correct-horse-battery"
    client.post("/api/v1/auth/register", json={"email": email, "password": password})

    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_rejects_wrong_password() -> None:
    email = "login.bad@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "right-password-123"})

    response = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-password-123"})

    assert response.status_code == 401
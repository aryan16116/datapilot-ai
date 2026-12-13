import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VALUES = [10, 11, 12, 10, 11, 12, 10, 11, 12, 10, 11, 900]
CSV = ("item,price\n" + "\n".join(f"i{n},{value}" for n, value in enumerate(VALUES))).encode()


def auth_headers() -> dict[str, str]:
    email = f"{uuid.uuid4().hex}@example.com"
    password = "a-strong-password-123"
    client.post("/api/v1/auth/register", json={"email": email, "password": password})
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def upload(headers: dict[str, str]) -> str:
    response = client.post(
        "/api/v1/datasets",
        files={"file": ("prices.csv", CSV, "text/csv")},
        headers=headers,
    )
    return response.json()["id"]


def test_anomalies_flags_the_outlier_in_own_dataset() -> None:
    headers = auth_headers()
    dataset_id = upload(headers)

    response = client.get(f"/api/v1/datasets/{dataset_id}/anomalies", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["flag_count"] == 1
    assert (body["flags"][0]["row"], body["flags"][0]["column"], body["flags"][0]["value"]) == (12, "price", 900.0)


def test_anomalies_of_another_users_dataset_is_not_found() -> None:
    owner = auth_headers()
    intruder = auth_headers()
    dataset_id = upload(owner)

    response = client.get(f"/api/v1/datasets/{dataset_id}/anomalies", headers=intruder)

    assert response.status_code == 404


def test_anomalies_requires_authentication() -> None:
    response = client.get(f"/api/v1/datasets/{uuid.uuid4()}/anomalies")

    assert response.status_code in (401, 403)
    
def upload_csv(headers: dict[str, str], content: bytes) -> str:
    response = client.post(
        "/api/v1/datasets",
        files={"file": ("table.csv", content, "text/csv")},
        headers=headers,
    )
    return response.json()["id"]


def test_isolation_forest_method_flags_the_extreme_row() -> None:
    values = [10 + (n % 5) for n in range(29)] + [900]
    content = ("item,price\n" + "\n".join(f"i{n},{value}" for n, value in enumerate(values))).encode()
    headers = auth_headers()
    dataset_id = upload_csv(headers, content)

    response = client.get(f"/api/v1/datasets/{dataset_id}/anomalies?method=isolation_forest", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["method"] == "isolation_forest"
    assert body["flags"][0]["row"] == 30


def test_unknown_anomaly_method_is_rejected() -> None:
    headers = auth_headers()
    dataset_id = upload(headers)

    response = client.get(f"/api/v1/datasets/{dataset_id}/anomalies?method=magic", headers=headers)

    assert response.status_code == 422
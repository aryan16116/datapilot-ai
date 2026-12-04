import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VALID_CSV = b"product,price,quantity\nPen,10,5\nBook,50,2\n"


def auth_headers() -> dict[str, str]:
    email = f"{uuid.uuid4().hex}@example.com"
    password = "a-strong-password-123"
    client.post("/api/v1/auth/register", json={"email": email, "password": password})
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_upload_requires_authentication() -> None:
    response = client.post("/api/v1/datasets", files={"file": ("sales.csv", VALID_CSV, "text/csv")})

    assert response.status_code in (401, 403)


def test_upload_valid_csv_succeeds() -> None:
    response = client.post(
        "/api/v1/datasets",
        files={"file": ("sales.csv", VALID_CSV, "text/csv")},
        headers=auth_headers(),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["original_filename"] == "sales.csv"
    assert body["size_bytes"] == len(VALID_CSV)
    assert "storage_path" not in body


def test_upload_rejects_non_csv_extension() -> None:
    response = client.post(
        "/api/v1/datasets",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        headers=auth_headers(),
    )

    assert response.status_code == 415


def test_upload_rejects_header_only_csv() -> None:
    response = client.post(
        "/api/v1/datasets",
        files={"file": ("empty.csv", b"a,b,c\n", "text/csv")},
        headers=auth_headers(),
    )

    assert response.status_code == 400
def test_user_cannot_read_another_users_dataset() -> None:
    owner = auth_headers()
    intruder = auth_headers()

    upload = client.post(
        "/api/v1/datasets",
        files={"file": ("private.csv", VALID_CSV, "text/csv")},
        headers=owner,
    )
    dataset_id = upload.json()["id"]

    assert client.get(f"/api/v1/datasets/{dataset_id}", headers=owner).status_code == 200
    assert client.get(f"/api/v1/datasets/{dataset_id}", headers=intruder).status_code == 404


def test_dataset_list_only_shows_own_datasets() -> None:
    owner = auth_headers()
    other = auth_headers()

    upload = client.post(
        "/api/v1/datasets",
        files={"file": ("mine.csv", VALID_CSV, "text/csv")},
        headers=owner,
    )
    dataset_id = upload.json()["id"]

    owner_ids = [d["id"] for d in client.get("/api/v1/datasets", headers=owner).json()]
    other_ids = [d["id"] for d in client.get("/api/v1/datasets", headers=other).json()]

    assert dataset_id in owner_ids
    assert dataset_id not in other_ids


def test_profile_returns_summary_for_own_dataset() -> None:
    headers = auth_headers()
    upload = client.post(
        "/api/v1/datasets",
        files={"file": ("sales.csv", VALID_CSV, "text/csv")},
        headers=headers,
    )
    dataset_id = upload.json()["id"]

    response = client.get(f"/api/v1/datasets/{dataset_id}/profile", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["row_count"] == 2
    assert body["column_count"] == 3
    assert {c["name"] for c in body["columns"]} == {"product", "price", "quantity"}


def test_profile_of_another_users_dataset_is_not_found() -> None:
    owner = auth_headers()
    intruder = auth_headers()
    upload = client.post(
        "/api/v1/datasets",
        files={"file": ("private.csv", VALID_CSV, "text/csv")},
        headers=owner,
    )
    dataset_id = upload.json()["id"]

    response = client.get(f"/api/v1/datasets/{dataset_id}/profile", headers=intruder)

    assert response.status_code == 404


def upload_sample(headers: dict[str, str]) -> str:
    response = client.post(
        "/api/v1/datasets",
        files={"file": ("sales.csv", VALID_CSV, "text/csv")},
        headers=headers,
    )
    return response.json()["id"]


def test_query_returns_computed_rows() -> None:
    headers = auth_headers()
    dataset_id = upload_sample(headers)
    plan = {
        "group_by": ["product"],
        "measures": [{"agg": "sum", "column": "price", "alias": "total"}],
        "order_by": {"field": "total", "direction": "desc"},
    }

    response = client.post(f"/api/v1/datasets/{dataset_id}/query", json=plan, headers=headers)

    assert response.status_code == 200
    assert response.json()["rows"] == [["Book", 50], ["Pen", 10]]


def test_query_with_unknown_column_is_rejected() -> None:
    headers = auth_headers()
    dataset_id = upload_sample(headers)
    plan = {"group_by": ["profit_margin"], "measures": [{"agg": "count", "alias": "n"}]}

    response = client.post(f"/api/v1/datasets/{dataset_id}/query", json=plan, headers=headers)

    assert response.status_code == 422


def test_query_with_unknown_plan_field_is_rejected() -> None:
    headers = auth_headers()
    dataset_id = upload_sample(headers)
    plan = {"measures": [{"agg": "count", "alias": "n"}], "sql": "DROP TABLE users"}

    response = client.post(f"/api/v1/datasets/{dataset_id}/query", json=plan, headers=headers)

    assert response.status_code == 422


def test_query_on_another_users_dataset_is_not_found() -> None:
    owner = auth_headers()
    intruder = auth_headers()
    dataset_id = upload_sample(owner)
    plan = {"measures": [{"agg": "count", "alias": "n"}]}

    response = client.post(f"/api/v1/datasets/{dataset_id}/query", json=plan, headers=intruder)

    assert response.status_code == 404
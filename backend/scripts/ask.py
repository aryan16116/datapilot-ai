import json
import sys
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000/api/v1"
EMAIL = "demo.user@example.com"
PASSWORD = "demo-password-123"


def main() -> None:
    if len(sys.argv) < 3:
        print('Usage: uv run python scripts\\ask.py "your question" path\\to\\file.csv')
        return
    question, csv_path = sys.argv[1], Path(sys.argv[2])

    with httpx.Client(base_url=BASE, timeout=60) as client:
        client.post("/auth/register", json={"email": EMAIL, "password": PASSWORD})  # 409 if it exists, fine
        login = client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})
        login.raise_for_status()
        client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"

        datasets = client.get("/datasets").json()
        existing = next((d for d in datasets if d["original_filename"] == csv_path.name), None)
        if existing is not None:
            dataset_id = existing["id"]
        else:
            with csv_path.open("rb") as file:
                upload = client.post("/datasets", files={"file": (csv_path.name, file, "text/csv")})
            upload.raise_for_status()
            dataset_id = upload.json()["id"]

        answer = client.post(f"/datasets/{dataset_id}/ask", json={"question": question})
        print(json.dumps(answer.json(), indent=2))


main()
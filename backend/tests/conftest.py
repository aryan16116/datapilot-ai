import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import text

# Point the whole test run at a separate database BEFORE the app is imported.
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://datapilot:datapilot_dev_password@localhost:5432/datapilot_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

from app.config import get_settings
from app.db import engine

if not engine.url.database or not engine.url.database.endswith("_test"):
    raise RuntimeError("Refusing to run tests: the database name must end with '_test'.")


@pytest.fixture(scope="session", autouse=True)
def clean_test_database() -> None:
    """Start every test run from empty tables. Safe because the name check above guarantees a *_test database."""
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE query_runs, datasets, users CASCADE"))


@pytest.fixture(autouse=True)
def isolated_storage(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Uploaded files from tests go into a temporary folder, not backend/storage."""
    monkeypatch.setattr("app.api.datasets.STORAGE_DIR", tmp_path / "datasets")


@pytest.fixture(autouse=True)
def no_real_ai_key(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Blank the AI key for every test, even if one is set in the shell or in backend/.env."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
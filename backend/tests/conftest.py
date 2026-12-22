from collections.abc import Iterator

import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def no_real_ai_key(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Blank the AI key for every test, even if one is set in the shell or in backend/.env."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
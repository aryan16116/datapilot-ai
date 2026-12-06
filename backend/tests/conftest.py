import pytest


@pytest.fixture(autouse=True)
def no_real_ai_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make sure tests never call a real AI provider, even if a key is set in the shell."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
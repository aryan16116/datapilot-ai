from pathlib import Path

import pytest

from app.ai.deps import UnavailableProvider, get_plan_provider
from app.ai.gemini import GeminiProvider
from app.config import Settings, get_settings


def test_environment_variable_overrides_the_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_EXPIRE_MINUTES", "5")

    assert Settings(_env_file=None).jwt_expire_minutes == 5


def test_values_are_read_from_an_env_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_API_KEY=file-key\n")

    assert Settings(_env_file=env_file).gemini_api_key == "file-key"


def test_environment_variable_beats_the_env_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_API_KEY=file-key\n")
    monkeypatch.setenv("GEMINI_API_KEY", "shell-key")

    assert Settings(_env_file=env_file).gemini_api_key == "shell-key"


def test_unrelated_lines_in_the_env_file_are_ignored(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("SOMETHING_ELSE=1\nGEMINI_API_KEY=k\n")

    assert Settings(_env_file=env_file).gemini_api_key == "k"


def test_default_jwt_secret_is_long_enough(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("JWT_SECRET", raising=False)

    assert len(Settings(_env_file=None).jwt_secret.encode()) >= 32


def test_provider_is_unavailable_without_a_key() -> None:
    assert isinstance(get_plan_provider(), UnavailableProvider)


def test_provider_is_gemini_when_a_key_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    get_settings.cache_clear()

    assert isinstance(get_plan_provider(), GeminiProvider)
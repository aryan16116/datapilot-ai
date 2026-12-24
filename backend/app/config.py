from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    """Configuration read from environment variables, then from backend/.env, then these defaults."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    database_url: str = "postgresql+psycopg://datapilot:datapilot_dev_password@localhost:5432/datapilot"
    jwt_secret: str = "dev-only-secret-change-me-0123456789abcdef0123456789"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    gemini_api_key: str = ""
    send_value_hints: bool = True
    gemini_model: str = "gemini-3.1-flash-lite"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

JWT_SECRET = settings.jwt_secret
JWT_ALGORITHM = settings.jwt_algorithm
JWT_EXPIRE_MINUTES = settings.jwt_expire_minutes
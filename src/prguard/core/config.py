
from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "PRGuard API"
    app_version: str = "0.1.0"
    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    github_webhook_secret: SecretStr | None = None

    github_app_id: int | None = None
    github_app_installation_id: int | None = None
    github_app_private_key: SecretStr | None = None

    github_api_url: str = "https://api.github.com"
    github_api_version: str = "2026-03-10"

    redis_url: str = "redis://localhost:6379/0"

    # AI Provider Configuration
    groq_api_key: SecretStr | None = None
    groq_model: str = "openai/gpt-oss-20b"
    ai_model_temperature: float = 0.1
    ai_model_timeout: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()

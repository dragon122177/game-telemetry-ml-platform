from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./.data/astra-arena.db"
    redis_url: str | None = None
    token_secret: str = Field(default="local-development-secret-change-me-please", min_length=32)
    token_ttl_minutes: int = Field(default=60, ge=5, le=1440)
    model_directory: Path = Path("models")
    auto_seed: bool = True
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    log_level: str = "INFO"

    @field_validator("redis_url", mode="before")
    @classmethod
    def empty_url_is_none(cls, value: object) -> object:
        return None if value == "" else value

    @property
    def allowed_origins(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    def prepare_directories(self) -> None:
        self.model_directory.mkdir(parents=True, exist_ok=True)
        if self.database_url.startswith("sqlite") and "///" in self.database_url:
            raw_path = self.database_url.split("///", maxsplit=1)[1]
            if raw_path != ":memory:":
                Path(raw_path).parent.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_STREAM_SECRET = "local-development-stream-ticket-secret-change-me"


class Settings(BaseSettings):
    APP_ENV: str = "development"
    HOST: str = "127.0.0.1"
    PORT: int = 8200
    MULTIMEDIA_DOWNLOAD_WORKERS: int = 2
    MULTIMEDIA_DOWNLOAD_TEMP_DIR: Path = Path("../../data/multimedia/downloads/temp")
    MULTIMEDIA_DOWNLOAD_COMPLETED_DIR: Path = Path("../../data/multimedia/downloads/completed")
    MULTIMEDIA_AFFILIATE_LINK: str | None = None
    MULTIMEDIA_PUBLIC_BASE_URL: str = "http://127.0.0.1:8200"
    STREAM_BASE_URL: str = "http://127.0.0.1:8787"
    STREAM_TICKET_SECRET: str = DEV_STREAM_SECRET
    STREAM_TICKET_TTL_SECONDS: int = 300

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_runtime_settings(self) -> Settings:
        if self.MULTIMEDIA_DOWNLOAD_WORKERS < 1:
            raise ValueError("MULTIMEDIA_DOWNLOAD_WORKERS must be at least 1")
        if self.STREAM_TICKET_TTL_SECONDS < 30:
            raise ValueError("STREAM_TICKET_TTL_SECONDS must be at least 30")
        if len(self.STREAM_TICKET_SECRET) < 32:
            raise ValueError("STREAM_TICKET_SECRET must contain at least 32 characters")
        if self.APP_ENV.lower() == "production" and self.STREAM_TICKET_SECRET == DEV_STREAM_SECRET:
            raise ValueError("STREAM_TICKET_SECRET must be changed in production")
        self.MULTIMEDIA_AFFILIATE_LINK = self.MULTIMEDIA_AFFILIATE_LINK or None
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

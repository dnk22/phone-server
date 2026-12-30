from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Annotated, Any

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


def _local_target(value: str, driver: str) -> tuple[str, int, str]:
    try:
        url = make_url(value)
    except (ArgumentError, ValueError):
        raise ValueError("Invalid PostgreSQL URL") from None
    if (
        url.drivername != driver
        or url.host not in ("127.0.0.1", "::1")
        or url.port == 0
        or not url.database
        or not url.username
        or not url.password
        or url.query
    ):
        raise ValueError(
            f"Expected {driver} with credentials, loopback IP, database and no query options"
        )
    return url.host, url.port or 5432, url.database


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    APP_NAME: str = "Core API"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    MULTIMEDIA_SERVICE_URL: str = "http://127.0.0.1:8200"
    MULTIMEDIA_SERVICE_TIMEOUT_SECONDS: float = 30.0
    AUTOMATION_SERVICE_URL: str = "http://127.0.0.1:8300"
    STREAM_SERVICE_ENABLED: bool = True
    STREAM_SERVICE_URL: str = "http://127.0.0.1:8302"
    STREAM_SERVICE_TOKEN: str = "local-development-stream-service-token-change-me"
    STREAM_SERVICE_TIMEOUT_SECONDS: float = 40.0
    AGENT_INTERNAL_KEY: str = ""
    AGENT_MASTER_KEY_PATH: str = ""
    AGENT_MASTER_ORIGINS: str = ""
    AGENT_WEB_NETWORK_POLICY_ENABLED: bool = False
    AGENT_WEB_LAN_ORIGINS: str = ""
    AGENT_WEB_PUBLIC_ORIGINS: str = ""
    AGENT_DISCOVERY_ENABLED: bool = False
    AGENT_DISCOVERY_ORIGIN: str = ""
    AGENT_DISCOVERY_INTERFACE: str = ""
    AGENT_DISCOVERY_CA: str = ""
    AUTOMATION_SERVICE_TIMEOUT_SECONDS: float = 10.0

    DATABASE_URL: str = ""
    MIGRATION_DATABASE_URL: str | None = None
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 5
    DB_POOL_RECYCLE_SECONDS: int = 1800

    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    REFRESH_TOKEN_HASH_SECRET: str = ""
    PASSWORD_RESET_TOKEN_HASH_SECRET: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    PASSWORD_RESET_EXPIRE_MINUTES: int = 30
    PASSWORD_RESET_FRONTEND_URL: str = "http://localhost:5173/reset-password"
    ACCESS_TOKEN_COOKIE_NAME: str = "access_token"
    ACCESS_TOKEN_COOKIE_PATH: str = "/api/v1"
    REFRESH_TOKEN_COOKIE_NAME: str = "refresh_token"
    REFRESH_TOKEN_COOKIE_PATH: str = "/api/v1/auth"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"
    COOKIE_DOMAIN: str | None = None
    REGISTRATION_ENABLED: bool = True
    EMAIL_SENDER_BACKEND: str = "console"
    EMAIL_FROM_ADDRESS: str = "no-reply@example.com"
    EMAIL_FROM_NAME: str = "Core API"
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False
    SMTP_TIMEOUT_SECONDS: float = 10.0
    ALLOW_DEV_RESET_TOKEN_LOG: bool = False

    CORS_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )
    CORS_ORIGIN_REGEX: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
        hide_input_in_errors=True,
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        """Accept JSON arrays or comma-separated origin lists."""
        if value is None or isinstance(value, list):
            return value
        if isinstance(value, str):
            raw_value = value.strip()
            if not raw_value:
                return []
            if raw_value.startswith("["):
                parsed = json.loads(raw_value)
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ORIGINS JSON value must be a list.")
                return [str(origin).strip() for origin in parsed if str(origin).strip()]
            return [origin.strip() for origin in raw_value.split(",") if origin.strip()]
        raise ValueError(
            "CORS_ORIGINS must be a list, JSON array, or comma-separated string."
        )

    @model_validator(mode="after")
    def validate_required_runtime_settings(self) -> Settings:
        """Fail fast outside tests when required runtime secrets are absent."""
        environment = self.APP_ENV.lower()
        blank_cookie_fields = [
            name
            for name in (
                "ACCESS_TOKEN_COOKIE_NAME",
                "ACCESS_TOKEN_COOKIE_PATH",
                "REFRESH_TOKEN_COOKIE_NAME",
                "REFRESH_TOKEN_COOKIE_PATH",
            )
            if not getattr(self, name)
        ]
        if blank_cookie_fields:
            raise ValueError(
                f"Cookie setting(s) must not be blank: {', '.join(blank_cookie_fields)}"
            )
        invalid_cookie_paths = [
            name
            for name in ("ACCESS_TOKEN_COOKIE_PATH", "REFRESH_TOKEN_COOKIE_PATH")
            if not getattr(self, name).startswith("/")
        ]
        if invalid_cookie_paths:
            raise ValueError(
                f"Cookie path setting(s) must start with '/': {', '.join(invalid_cookie_paths)}"
            )
        if self.COOKIE_SAMESITE.lower() not in {"lax", "strict", "none"}:
            raise ValueError("COOKIE_SAMESITE must be one of: lax, strict, none")
        if self.COOKIE_SAMESITE.lower() == "none" and not self.COOKIE_SECURE:
            raise ValueError("COOKIE_SECURE must be true when COOKIE_SAMESITE=none")
        if environment == "production" and not self.COOKIE_SECURE:
            raise ValueError("COOKIE_SECURE must be true in production")
        if "*" in self.CORS_ORIGINS:
            raise ValueError(
                "CORS_ORIGINS cannot include '*' while credentialed CORS is enabled"
            )
        if self.DATABASE_URL or self.MIGRATION_DATABASE_URL:
            target = _local_target(self.DATABASE_URL, "postgresql+asyncpg")
            if self.MIGRATION_DATABASE_URL and target != _local_target(
                self.MIGRATION_DATABASE_URL, "postgresql+psycopg"
            ):
                raise ValueError(
                    "Runtime and migration URLs must target the same PostgreSQL database"
                )
        if environment == "test":
            return self
        missing = [
            name
            for name in (
                "DATABASE_URL",
                "JWT_SECRET_KEY",
                "REFRESH_TOKEN_HASH_SECRET",
                "PASSWORD_RESET_TOKEN_HASH_SECRET",
            )
            if not getattr(self, name)
        ]
        if missing:
            raise ValueError(
                f"Missing required environment setting(s): {', '.join(missing)}"
            )
        weak_secrets = [
            name
            for name in (
                "JWT_SECRET_KEY",
                "REFRESH_TOKEN_HASH_SECRET",
                "PASSWORD_RESET_TOKEN_HASH_SECRET",
            )
            if len(getattr(self, name)) < 32
        ]
        if weak_secrets:
            raise ValueError(
                "Secret environment setting(s) must be at least 32 characters: "
                + ", ".join(weak_secrets)
            )
        if self.EMAIL_SENDER_BACKEND not in {"console", "smtp"}:
            raise ValueError("EMAIL_SENDER_BACKEND must be one of: console, smtp")
        if self.EMAIL_SENDER_BACKEND == "smtp" and not self.SMTP_HOST:
            raise ValueError("SMTP_HOST is required when EMAIL_SENDER_BACKEND=smtp")
        if self.SMTP_USE_TLS and self.SMTP_USE_SSL:
            raise ValueError("SMTP_USE_TLS and SMTP_USE_SSL cannot both be true")
        if environment == "production" and self.ALLOW_DEV_RESET_TOKEN_LOG:
            raise ValueError("ALLOW_DEV_RESET_TOKEN_LOG cannot be true in production")
        if self.MULTIMEDIA_SERVICE_TIMEOUT_SECONDS <= 0:
            raise ValueError(
                "MULTIMEDIA_SERVICE_TIMEOUT_SECONDS must be greater than zero"
            )
        if self.STREAM_SERVICE_TIMEOUT_SECONDS <= 0:
            raise ValueError("STREAM_SERVICE_TIMEOUT_SECONDS must be positive")
        if self.AUTOMATION_SERVICE_TIMEOUT_SECONDS <= 0:
            raise ValueError(
                "AUTOMATION_SERVICE_TIMEOUT_SECONDS must be greater than zero"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance for process-wide configuration."""
    if os.environ.get("APP_ENV", "").lower() == "test":
        return Settings(_env_file=None)
    return Settings()

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_ENV: str = "development"
    AGENT_INTERNAL_KEY: str = ""
    CORE_INTERNAL_URL: str = "http://127.0.0.1:8000"
    PHONE_MASTER_URL: str = ""
    HOST: str = "127.0.0.1"
    PORT: int = 8300
    SCREEN_STREAM_GATEWAY_INTERNAL_URL: str = "http://127.0.0.1:8301"
    SCREEN_STREAM_GATEWAY_PUBLIC_URL: str = "ws://127.0.0.1:8301"
    SCREEN_STREAM_INTERNAL_TOKEN: str = (
        "local-development-stream-internal-token-change-me"
    )
    SCREEN_STREAM_VIEWER_TOKEN_TTL_SECONDS: int = 300
    SCREEN_STREAM_IDLE_TIMEOUT_SECONDS: int = 10
    SCREEN_STREAM_GATEWAY_TIMEOUT_SECONDS: float = 5.0
    SCREEN_STREAM_DEFAULT_PROFILE: Literal["preview", "focus"] = "preview"
    SCREEN_STREAM_PRODUCER_SOCKET_PATH: str = (
        "/tmp/phone-server-screen-stream-producer.sock"
    )
    SCREEN_STREAM_PRODUCER_TIMEOUT_SECONDS: float = 10.0
    # Production devices excluded from provisioning. Comma-separated, set via
    # PHONE_PROTECTED_DEVICE_SERIALS / PHONE_PROTECTED_DEVICE_IDS. Defaults
    # preserve protection for the existing production K20 out of the box.
    PROTECTED_DEVICE_SERIALS: str = "24d08b85"
    PROTECTED_DEVICE_IDS: str = "device-184290df185e4f3fc4eb"
    ADB_PATH: str = "adb"
    ADB_COMMAND_TIMEOUT_SECONDS: float = 8.0
    ADB_DISCOVERY_INTERVAL_SECONDS: float = 3.0
    ADB_HEALTH_REFRESH_SECONDS: float = 10.0
    ADB_STORAGE_HEALTH_REFRESH_SECONDS: float = 60.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_runtime(self) -> Settings:
        for name in ("SCREEN_STREAM_INTERNAL_TOKEN",):
            if len(getattr(self, name)) < 32:
                raise ValueError(f"{name} must contain at least 32 characters")
        if not self.SCREEN_STREAM_GATEWAY_PUBLIC_URL.startswith(("ws://", "wss://")):
            raise ValueError("SCREEN_STREAM_GATEWAY_PUBLIC_URL must be a WebSocket URL")
        if self.SCREEN_STREAM_IDLE_TIMEOUT_SECONDS < 1:
            raise ValueError("SCREEN_STREAM_IDLE_TIMEOUT_SECONDS must be positive")
        if self.SCREEN_STREAM_PRODUCER_TIMEOUT_SECONDS <= 0:
            raise ValueError("SCREEN_STREAM_PRODUCER_TIMEOUT_SECONDS must be positive")
        if any(
            value <= 0
            for value in (
                self.ADB_COMMAND_TIMEOUT_SECONDS,
                self.ADB_DISCOVERY_INTERVAL_SECONDS,
                self.ADB_HEALTH_REFRESH_SECONDS,
                self.ADB_STORAGE_HEALTH_REFRESH_SECONDS,
            )
        ):
            raise ValueError(
                "ADB timeout, discovery, and health intervals must be positive"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

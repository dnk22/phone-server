from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_ENV: str = "development"
    HOST: str = "127.0.0.1"
    PORT: int = 8300
    DEVICE_AGENT_BOOTSTRAP_TOKEN: str = "local-development-device-bootstrap-token-change-me"
    AUTOMATION_WORKER_WS_PUBLIC_URL: str = "ws://127.0.0.1:8300/ws/v1/device-agents"
    WORKER_HEARTBEAT_INTERVAL_SECONDS: int = 10
    WORKER_OFFLINE_AFTER_SECONDS: int = 30
    SCREEN_STREAM_GATEWAY_INTERNAL_URL: str = "http://127.0.0.1:8301"
    SCREEN_STREAM_GATEWAY_PUBLIC_URL: str = "ws://127.0.0.1:8301"
    SCREEN_STREAM_INTERNAL_TOKEN: str = "local-development-stream-internal-token-change-me"
    SCREEN_STREAM_VIEWER_TOKEN_TTL_SECONDS: int = 300
    SCREEN_STREAM_IDLE_TIMEOUT_SECONDS: int = 10
    SCREEN_STREAM_GATEWAY_TIMEOUT_SECONDS: float = 5.0
    SCREEN_STREAM_DEFAULT_PROFILE: Literal["preview", "focus"] = "preview"
    SCREEN_STREAM_PRODUCER_SOCKET_PATH: str = "/tmp/phone-server-screen-stream-producer.sock"
    SCREEN_STREAM_PRODUCER_TIMEOUT_SECONDS: float = 10.0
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
        for name in ("DEVICE_AGENT_BOOTSTRAP_TOKEN", "SCREEN_STREAM_INTERNAL_TOKEN"):
            if len(getattr(self, name)) < 32:
                raise ValueError(f"{name} must contain at least 32 characters")
        if not self.AUTOMATION_WORKER_WS_PUBLIC_URL.startswith(("ws://", "wss://")):
            raise ValueError("AUTOMATION_WORKER_WS_PUBLIC_URL must be a WebSocket URL")
        if not self.SCREEN_STREAM_GATEWAY_PUBLIC_URL.startswith(("ws://", "wss://")):
            raise ValueError("SCREEN_STREAM_GATEWAY_PUBLIC_URL must be a WebSocket URL")
        if self.WORKER_HEARTBEAT_INTERVAL_SECONDS < 1:
            raise ValueError("WORKER_HEARTBEAT_INTERVAL_SECONDS must be positive")
        if self.WORKER_OFFLINE_AFTER_SECONDS <= self.WORKER_HEARTBEAT_INTERVAL_SECONDS:
            raise ValueError("WORKER_OFFLINE_AFTER_SECONDS must exceed heartbeat interval")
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
            raise ValueError("ADB timeout, discovery, and health intervals must be positive")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

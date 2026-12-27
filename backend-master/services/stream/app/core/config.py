from __future__ import annotations

from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SERVICE_TOKEN = "local-development-stream-service-token-change-me"
DEV_GATEWAY_TOKEN = "local-development-stream-internal-token-change-me"


class Settings(BaseSettings):
    APP_ENV: str = "development"
    AUTOMATION_SERVICE_URL: str = "http://127.0.0.1:8300"
    STREAM_SERVICE_TOKEN: str = DEV_SERVICE_TOKEN
    STREAM_TARGET_TIMEOUT_SECONDS: float = 20.0
    SCREEN_STREAM_GATEWAY_INTERNAL_URL: str = "http://127.0.0.1:8301"
    SCREEN_STREAM_GATEWAY_PUBLIC_URL: str = "ws://127.0.0.1:8301"
    SCREEN_STREAM_INTERNAL_TOKEN: str = DEV_GATEWAY_TOKEN
    SCREEN_STREAM_VIEWER_TOKEN_TTL_SECONDS: int = 300
    SCREEN_STREAM_IDLE_TIMEOUT_SECONDS: int = 10
    SCREEN_STREAM_GATEWAY_TIMEOUT_SECONDS: float = 5.0
    SCREEN_STREAM_DEFAULT_PROFILE: Literal["preview", "focus"] = "preview"
    SCREEN_STREAM_PRODUCER_SOCKET_PATH: str = "/tmp/phone-server-screen-stream-producer.sock"
    SCREEN_STREAM_PRODUCER_TIMEOUT_SECONDS: float = 10.0

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True)

    @model_validator(mode="after")
    def validate_runtime(self) -> Settings:
        for url in (self.AUTOMATION_SERVICE_URL, self.SCREEN_STREAM_GATEWAY_INTERNAL_URL):
            parsed = urlsplit(url)
            if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "::1", "localhost") or parsed.username or parsed.password or parsed.path not in ("", "/") or parsed.query or parsed.fragment:
                raise ValueError("Stream internal HTTP endpoints must be loopback")
        if not self.SCREEN_STREAM_GATEWAY_PUBLIC_URL.startswith(("ws://", "wss://")):
            raise ValueError("SCREEN_STREAM_GATEWAY_PUBLIC_URL must be a WebSocket URL")
        if min(len(self.STREAM_SERVICE_TOKEN), len(self.SCREEN_STREAM_INTERNAL_TOKEN)) < 32 or self.STREAM_SERVICE_TOKEN == self.SCREEN_STREAM_INTERNAL_TOKEN:
            raise ValueError("Separate stream API and gateway tokens of at least 32 characters are required")
        if self.APP_ENV.lower() == "production" and (self.STREAM_SERVICE_TOKEN == DEV_SERVICE_TOKEN or self.SCREEN_STREAM_INTERNAL_TOKEN == DEV_GATEWAY_TOKEN):
            raise ValueError("Production stream tokens must be configured")
        if min(self.STREAM_TARGET_TIMEOUT_SECONDS, self.SCREEN_STREAM_GATEWAY_TIMEOUT_SECONDS, self.SCREEN_STREAM_PRODUCER_TIMEOUT_SECONDS, self.SCREEN_STREAM_IDLE_TIMEOUT_SECONDS, self.SCREEN_STREAM_VIEWER_TOKEN_TTL_SECONDS) <= 0:
            raise ValueError("Stream timeouts must be positive")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

from __future__ import annotations

from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_ENV: str = "development"
    AGENT_INTERNAL_KEY: str = ""
    CORE_INTERNAL_URL: str = "http://127.0.0.1:8000"
    PHONE_MASTER_URL: str = ""
    PHONE_MASTER_PROFILE_PATH: str = ""
    PHONE_DISCOVERY_ENABLED: bool = False
    PHONE_DISCOVERY_INTERFACE: str = ""
    PHONE_USB_REVERSE_DEVICE_IDS: str = ""
    PHONE_TAILSCALE_POLICY_PATH: str = ""
    PHONE_TAILSCALE_CLI: str = ""
    PHONE_STREAM_OVERLAY_DEVICE_IDS: str = ""
    PHONE_LAN_INTERFACE: str = ""
    PHONE_LAN_DEVICE_IDS: str = ""
    HOST: str = "127.0.0.1"
    PORT: int = 8300
    STREAM_SERVICE_TOKEN: str = "local-development-stream-service-token-change-me"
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

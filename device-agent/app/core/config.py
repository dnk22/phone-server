from __future__ import annotations

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    master_url: str = Field("http://127.0.0.1:8300", validation_alias="AUTOMATION_MASTER_URL")
    bootstrap_token: str = Field(
        "local-development-device-bootstrap-token-change-me",
        validation_alias="DEVICE_AGENT_BOOTSTRAP_TOKEN",
    )
    worker_id: str = Field("", validation_alias="DEVICE_WORKER_ID")
    device_id: str = Field("", validation_alias="DEVICE_ID")
    physical_id: str = Field("", validation_alias="DEVICE_PHYSICAL_ID")
    device_name: str = Field("Worker Device", validation_alias="DEVICE_NAME")
    agent_link: str = Field("lan", validation_alias="DEVICE_AGENT_LINK")
    model: str | None = Field(None, validation_alias="DEVICE_MODEL")
    android_version: str | None = Field(None, validation_alias="ANDROID_VERSION")
    resolution: str | None = Field(None, validation_alias="DEVICE_RESOLUTION")
    ui_automation: bool = Field(False, validation_alias="DEVICE_UI_AUTOMATION")
    adb_tcpip_ready: bool = Field(False, validation_alias="ADB_TCPIP_READY")
    adb_tcpip_port: int = Field(5555, validation_alias="ADB_TCPIP_PORT")
    overlay_adb_endpoint: str = Field("", validation_alias="OVERLAY_ADB_ENDPOINT")
    health_refresh_seconds: float = Field(10, validation_alias="DEVICE_HEALTH_REFRESH_SECONDS")
    storage_health_refresh_seconds: float = Field(
        60,
        validation_alias="DEVICE_STORAGE_HEALTH_REFRESH_SECONDS",
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @model_validator(mode="after")
    def validate_runtime(self) -> Settings:
        self.master_url = self.master_url.rstrip("/")
        if self.agent_link not in {"local", "lan", "wan"}:
            raise ValueError("DEVICE_AGENT_LINK must be local, lan, or wan")
        if not 0 < self.adb_tcpip_port < 65536:
            raise ValueError("ADB_TCPIP_PORT must be between 1 and 65535")
        if len(self.bootstrap_token) < 32:
            raise ValueError("DEVICE_AGENT_BOOTSTRAP_TOKEN must contain at least 32 characters")
        if self.health_refresh_seconds <= 0 or self.storage_health_refresh_seconds <= 0:
            raise ValueError("Device health refresh intervals must be positive")
        return self

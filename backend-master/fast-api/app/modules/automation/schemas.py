from datetime import datetime
from typing import Literal

from pydantic import Field

from app.shared.schemas import APIModel


class AutomationWorkflowSummary(APIModel):
    name: str
    version: str
    status: str
    updated_at: datetime


class AutomationWorkflowListResponse(APIModel):
    items: list[AutomationWorkflowSummary]


class AutomationBatteryHealth(APIModel):
    level_percent: int | None
    charging: bool | None
    temperature_c: float | None
    status: Literal["unknown", "charging", "discharging", "not_charging", "full"] | None = None
    health: Literal["unknown", "good", "overheat", "dead", "over_voltage", "unspecified_failure", "cold"] | None = None
    plugged: bool | None = None
    power_sources: list[Literal["ac", "usb", "wireless", "dock"]] | None = Field(None, max_length=4)
    voltage_mv: int | None = Field(None, ge=0, le=30000, strict=True)
    charge_counter_uah: int | None = Field(None, ge=0, le=100000000, strict=True)
    max_charging_current_ua: int | None = Field(None, ge=0, le=100000000, strict=True)
    max_charging_voltage_uv: int | None = Field(None, ge=0, le=100000000, strict=True)
    technology: str | None = Field(None, max_length=32)


class AutomationCpuHealth(APIModel):
    usage_percent: float | None
    max_frequency_hz: int | None


class AutomationCapacityHealth(APIModel):
    used_bytes: int | None
    physical_total_bytes: int | None
    usable_total_bytes: int | None


class AutomationMemoryHealth(AutomationCapacityHealth):
    available_bytes: int | None = Field(None, ge=0, strict=True)


class AutomationDeviceHealth(APIModel):
    battery: AutomationBatteryHealth
    cpu: AutomationCpuHealth
    memory: AutomationMemoryHealth
    storage: AutomationCapacityHealth
    uptime_seconds: int | None
    updated_at: datetime


class AutomationDevice(APIModel):
    device_id: str
    name: str
    model: str | None
    android_version: str | None
    resolution: str | None
    battery: int | None
    charging: bool | None
    health: AutomationDeviceHealth | None
    connected: bool
    connection_label: Literal["USB", "LAN", "Remote", "Local"]
    presence_sources: list[Literal["adb_usb", "agent"]]
    last_seen_at: datetime
    capabilities: dict[str, bool]
    stream_available: bool
    stream_state: str


class AutomationDeviceListResponse(APIModel):
    items: list[AutomationDevice]


class AutomationStreamCreate(APIModel):
    profile: Literal["preview", "focus"] = "preview"


class AutomationStreamViewer(APIModel):
    ws_url: str
    token: str
    expires_at: datetime
    can_control: bool


class AutomationStreamSession(APIModel):
    session_id: str
    device_id: str
    status: str
    profile: Literal["preview", "focus"]
    viewer: AutomationStreamViewer

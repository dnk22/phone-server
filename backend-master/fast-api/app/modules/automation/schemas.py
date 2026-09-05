from datetime import datetime
from typing import Literal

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


class AutomationCpuHealth(APIModel):
    usage_percent: float | None
    temperature_c: float | None


class AutomationResourceUsage(APIModel):
    total_bytes: int | None
    used_bytes: int | None
    available_bytes: int | None
    used_percent: float | None


class AutomationDeviceHealth(APIModel):
    battery: AutomationBatteryHealth
    cpu: AutomationCpuHealth
    memory: AutomationResourceUsage
    storage: AutomationResourceUsage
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

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.devices.health import DeviceHealth
from app.domain.devices.models import Device
from app.domain.streams.models import StreamSession


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DeviceActionResponse(APIModel):
    message: str


class BatteryHealthResponse(APIModel):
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


class CpuHealthResponse(APIModel):
    usage_percent: float | None
    max_frequency_hz: int | None


class CapacityHealthResponse(APIModel):
    used_bytes: int | None
    physical_total_bytes: int | None
    usable_total_bytes: int | None


class MemoryHealthResponse(CapacityHealthResponse):
    available_bytes: int | None = Field(None, ge=0, strict=True)


class DeviceHealthResponse(APIModel):
    battery: BatteryHealthResponse
    cpu: CpuHealthResponse
    memory: MemoryHealthResponse
    storage: CapacityHealthResponse
    uptime_seconds: int | None
    updated_at: datetime

    @classmethod
    def from_domain(cls, health: DeviceHealth) -> DeviceHealthResponse:
        return cls(
            battery=BatteryHealthResponse(
                level_percent=health.battery.level_percent,
                charging=health.battery.charging,
                temperature_c=health.battery.temperature_c,
                status=health.battery.status,
                health=health.battery.health,
                plugged=health.battery.plugged,
                power_sources=health.battery.power_sources,
                voltage_mv=health.battery.voltage_mv,
                charge_counter_uah=health.battery.charge_counter_uah,
                max_charging_current_ua=health.battery.max_charging_current_ua,
                max_charging_voltage_uv=health.battery.max_charging_voltage_uv,
                technology=health.battery.technology,
            ),
            cpu=CpuHealthResponse(
                usage_percent=health.cpu.usage_percent,
                max_frequency_hz=health.cpu.max_frequency_hz,
            ),
            memory=MemoryHealthResponse(
                used_bytes=health.memory.used_bytes,
                available_bytes=health.memory.available_bytes,
                physical_total_bytes=health.memory.physical_total_bytes,
                usable_total_bytes=health.memory.usable_total_bytes,
            ),
            storage=CapacityHealthResponse(
                used_bytes=health.storage.used_bytes,
                physical_total_bytes=health.storage.physical_total_bytes,
                usable_total_bytes=health.storage.usable_total_bytes,
            ),
            uptime_seconds=health.uptime_seconds,
            updated_at=health.updated_at,
        )


class DeviceResponse(APIModel):
    device_id: str
    name: str
    model: str | None
    android_version: str | None
    resolution: str | None
    battery: int | None
    charging: bool | None
    health: DeviceHealthResponse | None
    connected: bool
    connection_label: Literal["USB", "LAN", "Remote", "Local"]
    presence_sources: list[Literal["adb_usb", "agent"]]
    last_seen_at: datetime
    capabilities: dict[str, bool]
    stream_available: bool
    stream_state: str

    @classmethod
    def from_domain(cls, device: Device) -> DeviceResponse:
        capabilities = dict(device.capabilities)
        capabilities["screen_stream"] = device.stream_available
        return cls(
            device_id=device.device_id,
            name=device.name,
            model=device.model,
            android_version=device.android_version,
            resolution=device.resolution,
            battery=device.battery,
            charging=device.charging,
            health=DeviceHealthResponse.from_domain(device.health)
            if device.health
            else None,
            connected=True,
            connection_label=device.connection_label,
            presence_sources=device.presence_sources,
            last_seen_at=device.last_seen_at,
            capabilities=capabilities,
            stream_available=device.stream_available,
            stream_state=device.stream_state,
        )


class DeviceListResponse(APIModel):
    items: list[DeviceResponse]


class CreateStreamRequest(APIModel):
    profile: Literal["preview", "focus"] | None = None
    allow_control: bool = False


class StreamViewerResponse(APIModel):
    ws_url: str
    token: str
    expires_at: datetime
    can_control: bool


class StreamSessionResponse(APIModel):
    session_id: str
    device_id: str
    status: str
    profile: Literal["preview", "focus"]
    viewer: StreamViewerResponse

    @classmethod
    def from_domain(cls, session: StreamSession) -> StreamSessionResponse:
        return cls(
            session_id=session.session_id,
            device_id=session.device_id,
            status=session.status,
            profile=session.profile,
            viewer=StreamViewerResponse(
                ws_url=session.viewer_ws_url,
                token=session.viewer_token,
                expires_at=session.viewer_expires_at,
                can_control=session.allow_control,
            ),
        )

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.application.devices.registry import network_from_payload
from app.domain.devices.models import Device
from app.domain.devices.health import DeviceHealth
from app.domain.streams.models import StreamSession


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AgentNetworkRequest(APIModel):
    interface_addresses: list[str] = Field(default_factory=list, max_length=32)
    active_address: str | None = Field(default=None, max_length=128)
    lan_ip_candidate: str | None = Field(default=None, max_length=128)
    adb_tcpip_ready: bool = False
    adb_tcpip_port: int | None = Field(default=None, ge=1, le=65535)
    overlay_adb_endpoint: str | None = Field(default=None, max_length=256)


class DeviceRegistrationRequest(APIModel):
    worker_id: str = Field(min_length=1, max_length=128)
    device_id: str = Field(min_length=1, max_length=128)
    physical_id: str = Field(min_length=1, max_length=256)
    name: str = Field(min_length=1, max_length=200)
    agent_link: Literal["local", "lan", "wan"]
    model: str | None = Field(default=None, max_length=200)
    android_version: str | None = Field(default=None, max_length=100)
    resolution: str | None = Field(default=None, max_length=50)
    capabilities: dict[str, bool] = Field(default_factory=dict)
    network: AgentNetworkRequest = Field(default_factory=AgentNetworkRequest)

    def registry_payload(self) -> dict[str, object]:
        payload = self.model_dump()
        payload["network"] = network_from_payload(self.network.model_dump())
        return payload


class DeviceRegistrationResponse(APIModel):
    accepted: bool = True
    worker_id: str
    device_id: str
    session_token: str
    websocket_url: str
    heartbeat_interval_seconds: int


class BatteryHealthResponse(APIModel):
    level_percent: int | None
    charging: bool | None
    temperature_c: float | None


class CpuHealthResponse(APIModel):
    usage_percent: float | None
    temperature_c: float | None


class ResourceUsageResponse(APIModel):
    total_bytes: int | None
    used_bytes: int | None
    available_bytes: int | None
    used_percent: float | None


class DeviceHealthResponse(APIModel):
    battery: BatteryHealthResponse
    cpu: CpuHealthResponse
    memory: ResourceUsageResponse
    storage: ResourceUsageResponse
    uptime_seconds: int | None
    updated_at: datetime

    @classmethod
    def from_domain(cls, health: DeviceHealth) -> DeviceHealthResponse:
        return cls(
            battery=BatteryHealthResponse(
                level_percent=health.battery.level_percent,
                charging=health.battery.charging,
                temperature_c=health.battery.temperature_c,
            ),
            cpu=CpuHealthResponse(
                usage_percent=health.cpu.usage_percent,
                temperature_c=health.cpu.temperature_c,
            ),
            memory=ResourceUsageResponse(
                total_bytes=health.memory.total_bytes,
                used_bytes=health.memory.used_bytes,
                available_bytes=health.memory.available_bytes,
                used_percent=health.memory.used_percent,
            ),
            storage=ResourceUsageResponse(
                total_bytes=health.storage.total_bytes,
                used_bytes=health.storage.used_bytes,
                available_bytes=health.storage.available_bytes,
                used_percent=health.storage.used_percent,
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
            health=DeviceHealthResponse.from_domain(device.health) if device.health else None,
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

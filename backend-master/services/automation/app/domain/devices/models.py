from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from app.domain.devices.health import DeviceHealth

AgentLink = Literal["local", "lan", "wan"]
ConnectionLabel = Literal["USB", "LAN", "Remote", "Local"]
PresenceSource = Literal["adb_usb", "agent"]
StreamTransport = Literal["adb_usb", "adb_tcpip"]


@dataclass(slots=True)
class AgentNetwork:
    interface_addresses: list[str] = field(default_factory=list)
    active_address: str | None = None
    lan_ip_candidate: str | None = None
    adb_tcpip_ready: bool = False
    adb_tcpip_port: int | None = None
    overlay_adb_endpoint: str | None = None


@dataclass(slots=True)
class AgentPresence:
    worker_id: str
    link: AgentLink
    network: AgentNetwork = field(default_factory=AgentNetwork)


@dataclass(slots=True)
class AdbUsbPresence:
    serial: str


@dataclass(slots=True)
class AgentRegistration:
    worker_id: str
    device_id: str
    physical_id: str
    name: str
    link: AgentLink
    model: str | None
    android_version: str | None
    resolution: str | None
    capabilities: dict[str, bool]
    network: AgentNetwork


@dataclass(slots=True)
class AdbDeviceProbe:
    serial: str
    physical_id: str
    name: str
    model: str | None
    android_version: str | None
    resolution: str | None


@dataclass(slots=True)
class Device:
    device_id: str
    physical_id: str
    name: str
    model: str | None = None
    android_version: str | None = None
    resolution: str | None = None
    battery: int | None = None
    charging: bool | None = None
    last_seen_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    capabilities: dict[str, bool] = field(default_factory=dict)
    health: DeviceHealth | None = None
    stream_state: str = "idle"
    active_session_id: str | None = None
    selected_stream_transport: StreamTransport | None = None
    agent: AgentPresence | None = field(default=None, repr=False)
    adb_usb: AdbUsbPresence | None = field(default=None, repr=False)
    last_command_result: dict[str, Any] | None = field(default=None, repr=False)

    @property
    def presence_sources(self) -> list[PresenceSource]:
        sources: list[PresenceSource] = []
        if self.adb_usb is not None:
            sources.append("adb_usb")
        if self.agent is not None:
            sources.append("agent")
        return sources

    @property
    def connection_label(self) -> ConnectionLabel:
        if self.adb_usb is not None:
            return "USB"
        if self.agent is None or self.agent.link == "local":
            return "Local"
        return "LAN" if self.agent.link == "lan" else "Remote"

    @property
    def stream_available(self) -> bool:
        if self.adb_usb is not None:
            return True
        if self.agent is None:
            return False
        if self.agent.link == "wan":
            return False
        return bool(
            self.agent.network.adb_tcpip_ready
            and self.agent.network.lan_ip_candidate
            and self.agent.network.adb_tcpip_port
        )

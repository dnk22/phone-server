from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal
import time

from app.domain.devices.health import DeviceHealth

AgentLink = Literal["local", "lan", "wan"]
ConnectionLabel = Literal["USB", "LAN", "Remote", "Local"]
PresenceSource = Literal["adb_usb", "agent"]
StreamTransport = Literal["adb_usb", "adb_tcpip", "adb_overlay"]


@dataclass(slots=True)
class AgentNetwork:
    interface_addresses: list[str] = field(default_factory=list)
    active_address: str | None = None
    lan_ip_candidate: str | None = None
    adb_tcpip_ready: bool = False
    adb_tcpip_port: int | None = None
    overlay_adb_endpoint: str | None = None
    overlay_verified: bool = False
    overlay_master_ip: str | None = None
    management_route: str | None = None
    ssh_reachability: str | None = None
    master_observed_peer: str | None = None
    reachability_checked_at: str | None = None

    def reachability_fresh(self):
        if self.reachability_checked_at is None:
            # V2 legacy/fixture observations have no timestamp; production
            # scoped probes always stamp their result.
            return True
        try:
            age = (datetime.now(UTC) - datetime.fromisoformat(self.reachability_checked_at)).total_seconds()
            return 0 <= age < 30
        except (ValueError, TypeError):
            return False


@dataclass(slots=True)
class AgentPresence:
    agent_id: str
    link: AgentLink
    network: AgentNetwork = field(default_factory=AgentNetwork)
    observed_at: float = field(default_factory=time.monotonic)

    def fresh(self):
        return time.monotonic() - self.observed_at < 30


def route_binding(agent: AgentPresence | None) -> tuple | None:
    if agent is None or not agent.fresh():
        return None
    n = agent.network
    if not n.reachability_fresh():
        return None
    return (agent.agent_id, agent.link, n.management_route, n.master_observed_peer,
            n.active_address, n.lan_ip_candidate, n.adb_tcpip_ready, n.adb_tcpip_port,
            n.ssh_reachability, n.overlay_verified, n.overlay_master_ip)


@dataclass(frozen=True, slots=True)
class NetworkStreamProof:
    binding: tuple
    usb_id: str
    observed_at: float = field(default_factory=time.monotonic)
    transport: StreamTransport = "adb_tcpip"
    policy_revision: int | None = 0
    verified_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def fresh(self) -> bool:
        return time.monotonic() - self.observed_at < 30


@dataclass(slots=True)
class AdbUsbPresence:
    serial: str


@dataclass(slots=True)
class AdbDeviceProbe:
    serial: str
    physical_id: str
    name: str
    model: str | None
    android_version: str | None
    resolution: str | None
    abi: str | None = None
    ip: str | None = None


@dataclass(slots=True)
class Device:
    device_id: str
    physical_id: str
    name: str
    model: str | None = None
    android_version: str | None = None
    resolution: str | None = None
    adb_seen: datetime | None = None
    adb_health: DeviceHealth | None = None
    probe: AdbDeviceProbe | None = None
    battery: int | None = None
    charging: bool | None = None
    last_seen_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    capabilities: dict[str, bool] = field(default_factory=dict)
    health: DeviceHealth | None = None
    agent: AgentPresence | None = field(default=None, repr=False)
    adb_usb: AdbUsbPresence | None = field(default=None, repr=False)
    expected_usb_id: str | None = field(default=None, repr=False)
    stream_proof: NetworkStreamProof | None = field(default=None, repr=False)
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
        proof = self.stream_proof
        if not proof or not proof.fresh() or proof.usb_id != self.expected_usb_id or proof.binding != route_binding(self.agent):
            return False
        from app.application.devices.network_policy import policy
        kind = "wan" if proof.transport == "adb_overlay" else "lan"
        allowed, _, revision = policy.decision(self.device_id, self.agent.agent_id, kind)
        return allowed and revision == proof.policy_revision

from __future__ import annotations

import asyncio
import hashlib
from datetime import UTC, datetime

from app.core.errors import ServiceError
from app.domain.devices.health import DeviceHealth, health_from_payload
from app.domain.devices.models import (
    AdbDeviceProbe,
    AdbUsbPresence,
    AgentNetwork,
    AgentPresence,
    Device,
    route_binding,
)


class DeviceRegistry:
    """Memory-only registry that contains live presence sources only."""

    def __init__(self) -> None:
        self._devices: dict[str, Device] = {}
        self._physical_devices: dict[str, str] = {}
        self._usb_aliases: dict[str, str] = {}
        self._adb_devices: dict[str, str] = {}
        self._lock = asyncio.Lock()

    async def configure_usb_aliases(self, aliases: dict[str, str]) -> None:
        async with self._lock:
            if len(set(aliases.values())) != len(aliases):
                raise RuntimeError("Conflicting USB associations")
            if any(
                aliases.get(raw, raw) != target
                for raw, target in (
                    (self._canonical_device_id(d.physical_id), d.device_id)
                    for d in self._devices.values()
                    if d.adb_usb
                )
            ):
                raise RuntimeError(
                    "Stop streams and restart Automation to change USB links"
                )
            self._usb_aliases = dict(aliases)
            for device in self._devices.values():
                self._set_expected_usb(device)

    async def invalidate_usb_associations(self) -> None:
        async with self._lock:
            self._usb_aliases.clear()
            for device in self._devices.values():
                self._set_expected_usb(device)

    async def usb_identities(self) -> dict[str, str]:
        async with self._lock:
            return {
                self._canonical_device_id(d.physical_id): d.device_id
                for d in self._devices.values()
                if d.adb_usb is not None
            }

    async def attach(self, device_id: str, agent_id: str, name: str, snapshot: dict):
        async with self._lock:
            device = self._devices.get(device_id)
            if not device:
                device = Device(device_id=device_id, physical_id="", name=name)
                self._devices[device_id] = device
            info = snapshot["device"]
            device.model = info["model"] or device.model
            device.android_version = info["android_version"] or device.android_version
            previous = route_binding(device.agent)
            device.agent = AgentPresence(
                agent_id=agent_id,
                link=info["link"],
                network=network_from_payload(snapshot["network"]),
            )
            self._set_expected_usb(device)
            if previous != route_binding(device.agent):
                device.stream_proof = None
            device.capabilities = {k: v for k, v in info["capabilities"].items() if k != "screen_stream"}
            if device.adb_usb:
                device.capabilities["screen_stream"] = True
            device.last_seen_at = datetime.now(UTC)
            health = health_from_payload(snapshot["health"])
            if health:
                self._apply_health(device, health)

    async def update_reachability(self, device_id, agent_id, snapshot):
        """Probe results must not refresh presence/health or revive a detached node."""
        async with self._lock:
            device = self._devices.get(device_id)
            if not device or not device.agent or device.agent.agent_id != agent_id or not device.agent.fresh():
                return
            previous = route_binding(device.agent)
            device.agent.network = network_from_payload(snapshot["network"])
            device.agent.link = snapshot["device"]["link"]
            if previous != route_binding(device.agent):
                device.stream_proof = None

    async def disconnect_agent(self, device_id: str):
        async with self._lock:
            device = self._devices.get(device_id)
            if device:
                device.agent = None
                device.stream_proof = None
                device.capabilities = {"screen_stream": True} if device.adb_usb else {}
                self._remove_if_absent(device)

    async def upsert_adb(self, probe: AdbDeviceProbe) -> Device:
        async with self._lock:
            device = self._device_for_identity(
                probe.physical_id,
                probe.name,
            )
            device.name = probe.name or device.name
            device.model = probe.model or device.model
            device.android_version = probe.android_version or device.android_version
            device.resolution = probe.resolution or device.resolution
            if device.adb_usb and device.adb_usb.serial != probe.serial:
                raise ServiceError(
                    "USB_IDENTITY_CONFLICT", "Ambiguous USB target", status_code=409
                )
            device.probe = probe
            device.adb_seen = datetime.now(UTC)
            if device.adb_usb is None:
                device.stream_proof = None
            device.adb_usb = AdbUsbPresence(serial=probe.serial)
            device.capabilities["screen_stream"] = True
            device.last_seen_at = datetime.now(UTC)
            self._adb_devices[probe.serial] = device.device_id
            return device

    async def update_adb_health(
        self,
        serial: str,
        health: DeviceHealth,
    ) -> None:
        async with self._lock:
            device_id = self._adb_devices.get(serial)
            device = self._devices.get(device_id) if device_id else None
            if device is not None and device.adb_usb is not None:
                device.adb_health = health
                self._apply_health(device, health)

    async def remove_adb(self, serial: str) -> str | None:
        async with self._lock:
            device_id = self._adb_devices.pop(serial, None)
            if device_id is None:
                return None
            device = self._devices.get(device_id)
            if (
                device is None
                or device.adb_usb is None
                or device.adb_usb.serial != serial
            ):
                return None
            device.stream_proof = None
            device.adb_usb = device.adb_seen = device.adb_health = device.probe = None
            self._remove_if_absent(device)
            return device_id

    async def get(self, device_id: str) -> Device:
        async with self._lock:
            device = self._devices.get(device_id)
            if device is None or not device.presence_sources:
                raise ServiceError(
                    "DEVICE_NOT_FOUND", "Device was not found.", status_code=404
                )
            return device

    async def list(self) -> list[Device]:
        async with self._lock:
            return [
                device for device in self._devices.values() if device.presence_sources
            ]

    @staticmethod
    def _apply_health(device: Device, health: DeviceHealth) -> None:
        if device.health is not None and device.health.updated_at > health.updated_at:
            return
        device.health = health
        device.battery = health.battery.level_percent
        device.charging = health.battery.charging

    def _device_for_identity(self, physical_id: str, name: str) -> Device:
        raw_id = self._canonical_device_id(physical_id)
        if (
            raw_id in self._usb_aliases.values()
            and self._usb_aliases.get(raw_id) != raw_id
        ):
            raise ServiceError(
                "USB_IDENTITY_CONFLICT",
                "USB identity is reserved for a different confirmed physical device.",
                status_code=409,
            )
        canonical_id = self._physical_devices.get(physical_id) or self._usb_aliases.get(
            raw_id, raw_id
        )
        device = self._devices.get(canonical_id)
        if device is None:
            device = Device(device_id=canonical_id, physical_id=physical_id, name=name)
            self._devices[device.device_id] = device
        device.physical_id = physical_id
        self._physical_devices[physical_id] = device.device_id
        return device

    def _set_expected_usb(self, device: Device) -> None:
        # Core persists the hash of the owner-confirmed USB identity, not a
        # telemetry serial. This survives Automation restarts without USB.
        expected = next((raw for raw, canonical in self._usb_aliases.items()
                         if canonical == device.device_id), None)
        if expected != device.expected_usb_id:
            device.stream_proof = None
            device.expected_usb_id = expected

    @staticmethod
    def _canonical_device_id(physical_id: str) -> str:
        digest = hashlib.sha256(physical_id.encode()).hexdigest()[:20]
        return f"device-{digest}"

    def _remove_if_absent(self, device: Device) -> None:
        if device.presence_sources:
            return
        self._devices.pop(device.device_id, None)
        if self._physical_devices.get(device.physical_id) == device.device_id:
            self._physical_devices.pop(device.physical_id, None)


def network_from_payload(payload: dict[str, object]) -> AgentNetwork:
    raw_addresses = payload.get("interface_addresses")
    addresses = (
        [str(value) for value in raw_addresses]
        if isinstance(raw_addresses, list)
        else []
    )
    raw_port = payload.get("adb_tcpip_port")
    return AgentNetwork(
        interface_addresses=addresses,
        active_address=_optional_str(payload.get("active_address")),
        lan_ip_candidate=_optional_str(payload.get("lan_ip_candidate")),
        adb_tcpip_ready=payload.get("adb_tcpip_ready") is True,
        adb_tcpip_port=raw_port
        if isinstance(raw_port, int) and 0 < raw_port < 65536
        else None,
        overlay_adb_endpoint=_optional_str(payload.get("overlay_adb_endpoint")),
        overlay_verified=payload.get("overlay_verified") is True,
        overlay_master_ip=_optional_str(payload.get("overlay_master_ip")),
        management_route=_optional_str(payload.get("management_route")),
        ssh_reachability=_optional_str(payload.get("ssh_reachability")),
        master_observed_peer=_optional_str(payload.get("master_observed_peer")),
        reachability_checked_at=_optional_str(payload.get("reachability_checked_at")),
    )


def _optional_str(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() else None

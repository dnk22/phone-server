from __future__ import annotations

import asyncio
import hashlib
from datetime import UTC, datetime, timedelta

from app.core.errors import ServiceError
from app.domain.devices.models import (
    AdbDeviceProbe,
    AdbUsbPresence,
    AgentLink,
    AgentNetwork,
    AgentPresence,
    AgentRegistration,
    Device,
)
from app.domain.devices.health import DeviceHealth, health_from_payload


class DeviceRegistry:
    """Memory-only registry that contains live presence sources only."""

    def __init__(self) -> None:
        self._devices: dict[str, Device] = {}
        self._physical_devices: dict[str, str] = {}
        self._pending_agents: dict[str, AgentRegistration] = {}
        self._worker_devices: dict[str, str] = {}
        self._adb_devices: dict[str, str] = {}
        self._lock = asyncio.Lock()

    async def register_agent(
        self,
        *,
        worker_id: str,
        device_id: str,
        physical_id: str,
        name: str,
        agent_link: AgentLink,
        model: str | None,
        android_version: str | None,
        resolution: str | None,
        capabilities: dict[str, bool],
        network: AgentNetwork,
    ) -> AgentRegistration:
        canonical_device_id = self._canonical_device_id(physical_id)
        registration = AgentRegistration(
            worker_id=worker_id,
            device_id=canonical_device_id,
            physical_id=physical_id,
            name=name,
            link=agent_link,
            model=model,
            android_version=android_version,
            resolution=resolution,
            capabilities=dict(capabilities),
            network=network,
        )
        async with self._lock:
            self._pending_agents[worker_id] = registration
        return registration

    async def pending_agent(self, worker_id: str) -> AgentRegistration:
        registration = self._pending_agents.get(worker_id)
        if registration is None:
            raise ServiceError("DEVICE_NOT_FOUND", "Worker registration was not found.", status_code=404)
        return registration

    async def connect_agent(self, worker_id: str) -> Device:
        async with self._lock:
            registration = self._pending_agents.get(worker_id)
            if registration is None:
                raise ServiceError("DEVICE_NOT_FOUND", "Worker registration was not found.", status_code=404)
            device = self._device_for_identity(
                registration.physical_id,
                registration.name,
            )
            device.name = registration.name
            device.model = registration.model or device.model
            device.android_version = registration.android_version or device.android_version
            device.resolution = registration.resolution or device.resolution
            device.capabilities.update(registration.capabilities)
            device.agent = AgentPresence(
                worker_id=worker_id,
                link=registration.link,
                network=registration.network,
            )
            device.last_seen_at = datetime.now(UTC)
            self._worker_devices[worker_id] = device.device_id
            return device

    async def disconnect_agent(self, worker_id: str) -> str | None:
        async with self._lock:
            device_id = self._worker_devices.pop(worker_id, None)
            if device_id is None:
                return None
            device = self._devices.get(device_id)
            if device is None or device.agent is None or device.agent.worker_id != worker_id:
                return None
            device.agent = None
            self._remove_if_absent(device)
            return device_id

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
                self._apply_health(device, health)

    async def remove_adb(self, serial: str) -> str | None:
        async with self._lock:
            device_id = self._adb_devices.pop(serial, None)
            if device_id is None:
                return None
            device = self._devices.get(device_id)
            if device is None or device.adb_usb is None or device.adb_usb.serial != serial:
                return None
            device.adb_usb = None
            self._remove_if_absent(device)
            return device_id

    async def get(self, device_id: str) -> Device:
        async with self._lock:
            device = self._devices.get(device_id)
            if device is None or not device.presence_sources:
                raise ServiceError("DEVICE_NOT_FOUND", "Device was not found.", status_code=404)
            return device

    async def by_worker(self, worker_id: str) -> Device:
        device_id = self._worker_devices.get(worker_id)
        if not device_id:
            raise ServiceError("DEVICE_NOT_FOUND", "Device was not found.", status_code=404)
        return await self.get(device_id)

    async def list(self) -> list[Device]:
        async with self._lock:
            return [device for device in self._devices.values() if device.presence_sources]

    async def apply_agent_message(self, worker_id: str, message: dict[str, object]) -> Device:
        device = await self.by_worker(worker_id)
        message_type = str(message.get("type") or "")
        async with self._lock:
            device.last_seen_at = datetime.now(UTC)
            if message_type == "heartbeat":
                health = health_from_payload(message.get("health"))
                if health is not None:
                    self._apply_health(device, health)
                else:
                    device.battery = _optional_int(message.get("battery"))
                    device.charging = _optional_bool(message.get("charging"))
                network = message.get("network")
                if isinstance(network, dict) and device.agent is not None:
                    device.agent.network = network_from_payload(network)
            elif message_type == "device.info":
                for key in ("name", "model", "android_version", "resolution"):
                    value = message.get(key)
                    if isinstance(value, str):
                        setattr(device, key, value)
            elif message_type == "capabilities" and isinstance(message.get("capabilities"), dict):
                device.capabilities.update(
                    {
                        str(key): bool(value)
                        for key, value in message["capabilities"].items()  # type: ignore[union-attr]
                    }
                )
            elif message_type == "command.result":
                device.last_command_result = dict(message)
            return device

    @staticmethod
    def _apply_health(device: Device, health: DeviceHealth) -> None:
        if device.health is not None and device.health.updated_at > health.updated_at:
            return
        device.health = health
        device.battery = health.battery.level_percent
        device.charging = health.battery.charging

    async def stale_agents(self, offline_after_seconds: int) -> list[str]:
        threshold = datetime.now(UTC) - timedelta(seconds=offline_after_seconds)
        async with self._lock:
            return [
                device.agent.worker_id
                for device in self._devices.values()
                if device.agent is not None and device.last_seen_at < threshold
            ]

    def _device_for_identity(self, physical_id: str, name: str) -> Device:
        canonical_id = self._physical_devices.get(physical_id) or self._canonical_device_id(physical_id)
        device = self._devices.get(canonical_id)
        if device is None:
            device = Device(device_id=canonical_id, physical_id=physical_id, name=name)
            self._devices[device.device_id] = device
        self._physical_devices[physical_id] = device.device_id
        return device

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
    addresses = [str(value) for value in raw_addresses] if isinstance(raw_addresses, list) else []
    raw_port = payload.get("adb_tcpip_port")
    return AgentNetwork(
        interface_addresses=addresses,
        active_address=_optional_str(payload.get("active_address")),
        lan_ip_candidate=_optional_str(payload.get("lan_ip_candidate")),
        adb_tcpip_ready=payload.get("adb_tcpip_ready") is True,
        adb_tcpip_port=raw_port if isinstance(raw_port, int) and 0 < raw_port < 65536 else None,
        overlay_adb_endpoint=_optional_str(payload.get("overlay_adb_endpoint")),
    )


def _optional_str(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _optional_int(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _optional_bool(value: object) -> bool | None:
    return value if isinstance(value, bool) else None

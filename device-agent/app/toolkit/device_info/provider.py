from __future__ import annotations

import ipaddress
import platform
import socket
from typing import Any

from app.core.config import Settings
from app.toolkit.identity.device_identity import DeviceIdentity


def registration_payload(settings: Settings, identity: DeviceIdentity) -> dict[str, Any]:
    return {
        "worker_id": identity.worker_id,
        "device_id": identity.device_id,
        "physical_id": identity.physical_id,
        "name": settings.device_name,
        "agent_link": settings.agent_link,
        "model": settings.model or platform.machine() or None,
        "android_version": settings.android_version,
        "resolution": settings.resolution,
        "capabilities": {"ui_automation": settings.ui_automation},
        "network": network_payload(settings),
    }


def heartbeat_payload(
    settings: Settings,
    health: dict[str, object] | None,
) -> dict[str, object]:
    return {
        "type": "heartbeat",
        "health": health,
        "network": network_payload(settings),
    }


def network_payload(settings: Settings) -> dict[str, object]:
    addresses = _interface_addresses()
    lan_candidates = [address for address in addresses if ipaddress.ip_address(address).is_private]
    active = _active_address()
    lan_candidate = active if active in lan_candidates else next(iter(lan_candidates), None)
    return {
        "interface_addresses": addresses,
        "active_address": active,
        "lan_ip_candidate": lan_candidate,
        "adb_tcpip_ready": settings.adb_tcpip_ready,
        "adb_tcpip_port": settings.adb_tcpip_port if settings.adb_tcpip_ready else None,
        "overlay_adb_endpoint": settings.overlay_adb_endpoint or None,
    }


def _interface_addresses() -> list[str]:
    try:
        infos = socket.getaddrinfo(socket.gethostname(), None, type=socket.SOCK_STREAM)
    except OSError:
        return []
    return sorted(
        {
            info[4][0]
            for info in infos
            if not ipaddress.ip_address(info[4][0].split("%", 1)[0]).is_loopback
        }
    )


def _active_address() -> str | None:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))
        return str(probe.getsockname()[0])
    except OSError:
        return None
    finally:
        probe.close()

import asyncio
import ipaddress
import os
import platform
import socket
from datetime import UTC, datetime
from urllib.parse import urlsplit

from .health import DeviceHealthCollector
from .services import run, services


def network(settings):
    url = urlsplit(settings.origin)
    active = None
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect((url.hostname, url.port or 443))
            active = sock.getsockname()[0]
    except OSError:
        pass
    addresses = {}
    for row in (run(["ip", "-o", "-4", "addr", "show"]) or "").splitlines():
        parts = row.split()
        if len(parts) >= 4 and parts[2] == "inet":
            addresses[parts[1]] = parts[3].split("/")[0]
    if active and active not in addresses.values():
        addresses["active"] = active
    lan = active if active and ipaddress.ip_address(active).is_private else None
    return {
        "active_address": active,
        "interfaces": addresses,
        "interface_addresses": list(addresses.values()),
        "lan_ip_candidate": lan,
        "ssh_port": settings.port,
        "adb_tcpip_ready": os.getenv("ADB_TCPIP_READY") == "true",
        "adb_tcpip_port": int(os.getenv("ADB_TCPIP_PORT", "5555")),
    }


def device():
    return {
        "model": run(["getprop", "ro.product.model"]) or platform.machine(),
        "android_version": run(["getprop", "ro.build.version.release"]),
        "arch": platform.machine(),
        "version": "2.0.0",
        "link": os.getenv("AGENT_LINK", "lan"),
        "capabilities": {"health": True, "logs": True, "ssh": True},
    }


async def collect(settings, cache):
    collector = DeviceHealthCollector(
        refresh_seconds=9, storage_refresh_seconds=60,
        root_telemetry=settings.root_telemetry,
    )
    info = await asyncio.to_thread(device)
    while True:
        try:
            health, net, sv = await asyncio.gather(
                collector.snapshot(),
                asyncio.to_thread(network, settings),
                asyncio.to_thread(services, settings),
            )
            cache.update(
                device={**info, "capabilities": {
                    **info["capabilities"],
                    "root_telemetry_enabled": collector.root.enabled,
                    "root_telemetry_available": collector.root.available is True,
                }},
                network=net,
                services=sv,
                health=health,
                checked_at=datetime.now(UTC).isoformat(),
            )
        except Exception:
            import logging

            logging.warning("Snapshot unavailable")
        await asyncio.sleep(10)

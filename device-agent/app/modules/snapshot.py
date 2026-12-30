import asyncio
import ipaddress
import os
import platform
import socket
from datetime import UTC, datetime
from urllib.parse import urlsplit

from .health import DeviceHealthCollector
from .services import run, services


def network(settings, local_address=None):
    url = urlsplit(settings.origin)
    active = local_address
    if active is None:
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
    source_present = not addresses or active in addresses.values()
    if active and source_present and active not in addresses.values():
        addresses["active"] = active
    lan = active if active and source_present and any(
        ipaddress.ip_address(active) in ipaddress.ip_network(cidr)
        for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    ) else None
    return {
        "active_address": active if source_present else None,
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

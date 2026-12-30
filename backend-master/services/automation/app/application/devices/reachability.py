from __future__ import annotations

import ipaddress
from dataclasses import dataclass

from app.core.errors import ServiceError
from app.domain.devices.models import Device, StreamTransport
from app.integrations.adb.client import AdbClient, AdbCommandError


@dataclass(frozen=True, slots=True)
class StreamTarget:
    transport: StreamTransport
    adb_target: str


class AdbReachabilityResolver:
    def __init__(self, adb: AdbClient) -> None:
        self._adb = adb

    async def resolve(self, device: Device) -> StreamTarget:
        if device.adb_usb is not None:
            return StreamTarget(transport="adb_usb", adb_target=device.adb_usb.serial)
        agent = device.agent
        if agent is None or not agent.fresh():
            raise ServiceError("ADB_DEVICE_UNREACHABLE", "No live ADB transport is available.", status_code=409)
        if agent.link == "wan":
            raise ServiceError(
                "REMOTE_ADB_TRANSPORT_UNAVAILABLE",
                "Remote presence is online, but no secure ADB transport is configured.",
                status_code=409,
            )
        network = agent.network
        if not network.adb_tcpip_ready or not network.lan_ip_candidate or not network.adb_tcpip_port:
            raise ServiceError(
                "ADB_TCPIP_NOT_READY",
                "ADB TCP/IP has not been provisioned for this device.",
                status_code=409,
            )
        try:
            address = ipaddress.ip_address(network.lan_ip_candidate)
        except ValueError as exc:
            raise ServiceError("ADB_DEVICE_UNREACHABLE", "The reported ADB endpoint is invalid.", status_code=409) from exc
        if not any(address in ipaddress.ip_network(cidr) for cidr in (
            "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"
        )):
            raise ServiceError(
                "REMOTE_ADB_TRANSPORT_UNAVAILABLE",
                "Public ADB endpoints are not allowed.",
                status_code=409,
            )
        if network.management_route is not None:
            from .lan import scoped
            import asyncio
            if (network.adb_tcpip_port != 5555 or not device.physical_id or network.ssh_reachability != "ready"
                    or not await asyncio.to_thread(scoped, device.device_id, network.master_observed_peer,
                        {"active_address": network.active_address, "lan_ip_candidate": network.lan_ip_candidate})):
                raise ServiceError("ADB_DEVICE_UNREACHABLE", "Verified private ADB target required.", status_code=409)
        endpoint = f"{address.compressed}:{network.adb_tcpip_port}"
        try:
            await self._adb.connect_tcpip(endpoint)
            if network.management_route is not None:
                if (await self._adb.shell(endpoint, "getprop", "ro.serialno")).strip() != device.physical_id:
                    raise AdbCommandError("Canonical USB association mismatch")
                if device.agent is not agent or not agent.fresh():
                    raise AdbCommandError("Agent endpoint changed during verification")
        except AdbCommandError as exc:
            raise ServiceError("ADB_DEVICE_UNREACHABLE", "The ADB TCP/IP endpoint is unreachable.", status_code=409) from exc
        return StreamTarget(transport="adb_tcpip", adb_target=endpoint)

"""Resolve only owner-associated, currently verified ADB targets."""
from __future__ import annotations

import asyncio
import hashlib
import re
import subprocess
from contextlib import suppress
from dataclasses import dataclass

from app.core.config import get_settings
from app.core.errors import ServiceError
from app.domain.devices.models import Device, NetworkStreamProof, StreamTransport, route_binding
from app.integrations.adb.client import AdbClient, AdbCommandError

from . import lan, overlay
from .network_policy import policy


@dataclass(frozen=True, slots=True)
class StreamTarget:
    transport: StreamTransport
    adb_target: str
    physical_id: str


def unavailable():
    return ServiceError("ADB_DEVICE_UNREACHABLE", "No verified ADB transport is available.", status_code=409)


def authorized_ids(value: str) -> set[str]:
    return {v.strip() for v in value.split(",") if v.strip()}


class AdbReachabilityResolver:
    def __init__(self, adb: AdbClient) -> None:
        self._adb = adb
        self._locks: dict[str, asyncio.Lock] = {}
        self._refresh_task: asyncio.Task | None = None

    def start(self, registry) -> None:
        if self._refresh_task is None:
            self._refresh_task = asyncio.create_task(self._refresh(registry), name="stream-readiness")

    async def close(self) -> None:
        if self._refresh_task:
            self._refresh_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._refresh_task
            self._refresh_task = None

    async def _refresh(self, registry) -> None:
        # Only explicitly scoped, associated devices; bounded batches, no scans.
        while True:
            await policy.refresh()
            devices = [d for d in await registry.list()
                       if d.expected_usb_id and not d.adb_usb and route_binding(d.agent)
                       and (policy.allows(d.device_id, d.agent.agent_id, "lan")
                            or policy.allows(d.device_id, d.agent.agent_id, "wan"))]
            for start in range(0, len(devices), 4):
                await asyncio.gather(*(self._probe(d) for d in devices[start:start + 4]))
            await asyncio.sleep(5)

    async def _probe(self, device):
        with suppress(ServiceError):
            await self.resolve(device, background=True)

    async def resolve(self, device: Device, *, background=False) -> StreamTarget:
        async with self._locks.setdefault(device.device_id, asyncio.Lock()):
            try:
                return await self._resolve(device, background=background)
            except (AdbCommandError, OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
                device.stream_proof = None
                raise unavailable() from exc
            except (ServiceError, asyncio.CancelledError):
                device.stream_proof = None
                raise

    async def _resolve(self, device: Device, *, background=False) -> StreamTarget:
        if device.adb_usb is not None:
            serial = device.adb_usb.serial
            if ":" in serial or not device.physical_id:
                raise unavailable()
            states = await self._adb.devices()
            if not any(s.serial == serial and s.state == "device" and s.is_usb for s in states):
                raise unavailable()
            physical = (await self._adb.shell(serial, "getprop", "ro.serialno")).strip()
            if not physical or physical != device.physical_id or not device.adb_usb or device.adb_usb.serial != serial:
                raise unavailable()
            return StreamTarget("adb_usb", serial, physical)

        agent = device.agent
        binding = route_binding(agent)
        expected = device.expected_usb_id
        if binding is None or not expected or agent is None:
            raise unavailable()
        await policy.refresh(force=not background)
        n = agent.network
        peer = n.master_observed_peer
        kind = "wan" if n.management_route == "tailscale" else "lan"
        decision = policy.decision(device.device_id, agent.agent_id, kind)
        if not decision[0]:
            raise unavailable()
        if not peer or n.ssh_reachability != "ready":
            raise unavailable()

        async def scope():
            if n.management_route == "tailscale" and agent.link == "wan":
                if (not n.overlay_verified or not n.overlay_master_ip
                        or not policy.allows(device.device_id, agent.agent_id, "wan")):
                    return None
                pair = await asyncio.to_thread(overlay.authorized_peer, device.device_id, agent.agent_id,
                                               peer, n.overlay_master_ip)
                return pair[1] if pair and pair[0] == peer else None
            if agent.link == "lan" and n.management_route not in (None, "usb_reverse", "tailscale"):
                return await asyncio.to_thread(lan.scoped, device.device_id, peer,
                    {"active_address": n.active_address, "lan_ip_candidate": n.lan_ip_candidate}, agent.agent_id)
            return None

        source = await scope()
        if not source:
            raise unavailable()
        is_overlay = n.management_route == "tailscale"
        port = await asyncio.to_thread(lan.verified_adb_tls_port, device.device_id, peer, source)
        tls = port is not None
        if not tls:
            # Legacy 5555 is LAN-only and must already be explicitly provisioned.
            if is_overlay or not n.adb_tcpip_ready or n.adb_tcpip_port != 5555:
                raise unavailable()
            if not await asyncio.to_thread(lan.verified_ssh_at, device.device_id, peer, source):
                raise unavailable()
            port = 5555
        if route_binding(device.agent) != binding or device.expected_usb_id != expected or device.adb_usb:
            raise unavailable()
        endpoint = f"{peer}:{port}"
        await self._adb.connect_tcpip(endpoint)
        physical = (await self._adb.shell(endpoint, "getprop", "ro.serialno")).strip()
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,256}", physical):
            raise unavailable()
        if "device-" + hashlib.sha256(physical.encode()).hexdigest()[:20] != expected:
            raise unavailable()
        if tls and (await self._adb.shell(endpoint, "getprop", "service.adb.tls.port")).strip() != str(port):
            raise unavailable()
        await policy.refresh(force=not background)
        if policy.decision(device.device_id, agent.agent_id, kind) != decision or await scope() != source or route_binding(device.agent) != binding or device.expected_usb_id != expected or device.adb_usb:
            raise unavailable()
        device.stream_proof = NetworkStreamProof(binding, expected, transport="adb_overlay" if is_overlay else "adb_tcpip", policy_revision=decision[2])
        return StreamTarget("adb_overlay" if is_overlay else "adb_tcpip", endpoint, physical)

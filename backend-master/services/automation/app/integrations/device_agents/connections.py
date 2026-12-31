"""Authenticated internal ingress from Core. All mutable presence is process-local."""

import asyncio
import copy
import logging
import secrets
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError
from starlette.requests import HTTPConnection

from app.api.schemas import DeviceHealthResponse
from app.core.config import get_settings
from app.dependencies import get_container
from app.integrations.provisioning.service import Phase, execute_phase

from .extensions import Request as ExtensionRequest, Result as ExtensionResult, execute as execute_extension

logger = logging.getLogger(__name__)
PROTOCOL_VERSION = 2
PROBE_INTERVAL = 20
PROBE_TTL = 30


def trusted(conn: HTTPConnection):
    key = get_settings().AGENT_INTERNAL_KEY
    if len(key) < 32 or not secrets.compare_digest(
        conn.headers.get("authorization", "").encode(), b"Bearer " + key.encode()
    ):
        raise HTTPException(401, "Unauthorized")


router = APIRouter(prefix="/internal/nodes", dependencies=[Depends(trusted)])


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Identity(Strict):
    agent_id: UUID
    device_id: str = Field(pattern=r"^device-[a-f0-9]{20}$")
    name: str = Field(max_length=80)
    verified_peer: str | None = Field(None, max_length=64)
    direct_ingress: bool = False


class Info(Strict):
    model: str | None
    android_version: str | None
    arch: str
    version: str
    link: Literal["local", "lan", "wan"]
    capabilities: dict[str, bool]


class Network(Strict):
    active_address: str | None
    interfaces: dict[str, str]
    interface_addresses: list[str]
    lan_ip_candidate: str | None
    ssh_port: int = Field(ge=1, le=65535)
    adb_tcpip_ready: bool
    adb_tcpip_port: int | None = Field(None, ge=1, le=65535)
    management_route: Literal["configured", "discovery", "usb_reverse", "tailscale"] | None = None
    management_peer: str | None = Field(None, max_length=64)
    management_local: str | None = Field(None, max_length=64)


class Service(Strict):
    state: Literal["running", "down", "unavailable"]
    enabled: bool | None


class Services(Strict):
    supervisor: bool | None
    ssh_listening: bool
    boot: bool
    agent: Service = Field(alias="device-agent")
    sshd: Service


class Snapshot(Strict):
    checked_at: AwareDatetime
    device: Info
    network: Network
    health: DeviceHealthResponse
    services: Services


class Command(Strict):
    command_id: UUID
    action: Literal[
        "device.info",
        "device.health",
        "network.status",
        "service.list",
        "service.status",
        "service.restart",
        "logs.tail",
        "agent.version",
    ]
    params: dict


@dataclass
class Session:
    ws: WebSocket
    ids: dict
    snapshot: dict = field(default_factory=dict)
    pending: dict = field(default_factory=dict)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    last_heartbeat: float = field(default_factory=time.monotonic)
    raw: dict = field(default_factory=dict)
    route_generation: int = 0
    probe_key: tuple | None = None
    probe_result: dict | None = None
    probe_at: float = 0.0
    probe_task: asyncio.Task | None = None

    def fresh(self) -> bool:
        if time.monotonic() - self.last_heartbeat >= 30:
            return False
        try:
            checked = datetime.fromisoformat(self.snapshot["checked_at"])
            age = (datetime.now(UTC) - checked).total_seconds()
        except (KeyError, TypeError, ValueError):
            return False
        return -30 <= age <= 35

    async def send(self, kind, **data):
        async with self.lock:
            if kind == "command" and not self.fresh():
                raise HTTPException(409, "Node telemetry stale")
            await asyncio.wait_for(
                self.ws.send_json(dict(self.ids, type=kind, **data)), 4
            )

    async def receive(self, timeout):
        msg = await asyncio.wait_for(self.ws.receive_json(), timeout)
        if not isinstance(msg, dict) or any(
            msg.get(k) != v for k, v in self.ids.items()
        ):
            raise ValueError("Invalid envelope")
        return msg

    def cancel(self):
        for future in self.pending.values():
            if not future.done():
                future.set_exception(HTTPException(409, "Session closed"))


live: dict[str, Session] = {}
guard = asyncio.Lock()
probe_limit = asyncio.Semaphore(4)


def route_key(snapshot):
    net = snapshot["network"]
    return (snapshot["device"]["link"], net.get("management_route"), net.get("management_peer"),
            net.get("management_local"), net.get("active_address"), net.get("lan_ip_candidate"),
            net.get("ssh_port"), net.get("adb_tcpip_ready"), net.get("adb_tcpip_port"),
            tuple(sorted(net.get("interfaces", {}).items())), snapshot["services"]["ssh_listening"])


def composed(session, node):
    value = copy.deepcopy(session.raw)
    net = value["network"]
    if net.get("management_route") is None:
        return value  # legacy V2 route has no scoped probe authority
    net.update(ssh_reachability="unavailable", master_observed_peer=node.verified_peer,
               overlay_verified=False, overlay_master_ip=None)
    net["lan_ip_candidate"] = None
    net["adb_tcpip_ready"] = False
    if net["management_route"] == "tailscale":
        value["device"]["link"] = "wan"
    if (session.probe_result is not None and session.probe_key == route_key(session.raw)
            and time.monotonic() - session.probe_at < PROBE_TTL):
        result = session.probe_result
        value["device"]["link"] = result["device"]["link"]
        proven = result["network"]
        for key in ("lan_ip_candidate", "adb_tcpip_ready", "ssh_reachability",
                    "overlay_verified", "overlay_master_ip", "master_observed_peer", "reachability_checked_at"):
            if key in proven:
                net[key] = proven[key]
    return value


async def probe(node, session, devices, key, generation, raw):
    from app.application.devices.lan import resolve_snapshot
    try:
        async with probe_limit:
            # Avoid probing a queued stale route or a replaced session.
            if live.get(node.device_id) is not session or session.route_generation != generation or route_key(session.raw) != key or not session.fresh():
                return
            started = time.monotonic()
            checked_at = datetime.now(UTC).isoformat()
            result = await resolve_snapshot(node.device_id, node.verified_peer, raw,
                                            str(node.agent_id), node.direct_ingress)
        async with guard:
            if (live.get(node.device_id) is not session or not session.fresh()
                    or session.route_generation != generation or route_key(session.raw) != key):
                return
            session.probe_key = key
            session.probe_at = started
            result["network"]["reachability_checked_at"] = checked_at
            session.probe_result = result
            session.snapshot = composed(session, node)
            await devices.update_reachability(node.device_id, str(node.agent_id), session.snapshot)
    except (OSError, ValueError, TypeError, RuntimeError, TimeoutError):
        logger.warning("Reachability probe unavailable")


def schedule_probe(node, session, devices):
    if session.raw["network"].get("management_route") is None:
        return
    key = route_key(session.raw)
    if session.probe_key != key:
        session.probe_result = None
    if session.probe_task and not session.probe_task.done():
        return
    if session.probe_key == key and time.monotonic() - session.probe_at < PROBE_INTERVAL:
        return
    session.probe_task = asyncio.create_task(probe(node, session, devices, key, session.route_generation, copy.deepcopy(session.raw)))


def supports_action(session, action):
    required = {"device.health": "health", "logs.tail": "logs",
                "service.restart": "ssh", "service.status": "ssh", "service.list": "ssh"}
    capability = required.get(action)
    return capability is None or session.snapshot["device"]["capabilities"].get(capability) is True



@router.get("")
async def snapshots():
    return {key: s.snapshot for key, s in live.items()}


@router.get("/inventory")
async def inventory():
    container = get_container()
    items = {}
    async with guard:
        for d in await container.devices.list():
            session = live.get(d.device_id)
            from app.application.devices.observations import observations
            item = items[d.device_id] = {"stream": d.stream_available,
                "connectivity": observations(d, session.snapshot if session and session.fresh() else None)}
            if session and session.fresh():
                item["agent"] = session.snapshot
            if d.adb_usb and d.adb_seen and d.probe:
                item["usb"] = {
                    "seen": d.adb_seen,
                    "model": d.probe.model,
                    "name": d.probe.name,
                    "android_version": d.probe.android_version,
                    "arch": d.probe.abi,
                    "resolution": d.probe.resolution,
                    "ip": d.probe.ip,
                    "health": DeviceHealthResponse.from_domain(d.adb_health)
                    if d.adb_health
                    else None,
                }
    return {"items": items, "discovery": container.adb_discovery.status()}


from . import network_policy as network


def network_trusted(conn: HTTPConnection):
    if not conn.client or conn.client.host not in ("127.0.0.1", "::1"):
        raise HTTPException(403, "Loopback required")


@router.get("/network/host", dependencies=[Depends(network_trusted)])
async def network_host():
    return network.host()


@router.get("/network/status/{device_id}", dependencies=[Depends(network_trusted)])
async def network_status(device_id: str):
    return await network.status(device_id)


@router.get("/network/usb-candidates", dependencies=[Depends(network_trusted)])
async def network_usb_candidates():
    return await network.candidates()


@router.post("/network/check", dependencies=[Depends(network_trusted)])
async def network_check(body: network.Check):
    return await network.check(body)


@router.get("/usb")
async def usb():
    devices = get_container().devices
    identities = await devices.usb_identities()
    return {"ids": list(identities.values()), "raw_ids": identities}


@router.post("/{device_id}/disconnect")
async def disconnect(device_id: str):
    async with guard:
        old = live.pop(device_id, None)
        if old:
            old.cancel()
            await get_container().devices.disconnect_agent(device_id)
    if old:
        await old.ws.close(code=1008)
    return {"ok": True}


@router.post("/{device_id}/dispatch")
async def dispatch(device_id: str, body: Command):
    key = str(body.command_id)
    current = None
    future = None
    try:
        async with asyncio.timeout(10):
            # Check and send against the same current session. Replacement or
            # revocation cannot remove the session between these operations.
            async with guard:
                current = live.get(device_id)
                if not current:
                    raise HTTPException(409, "Node offline")
                if not current.fresh():
                    raise HTTPException(409, "Node telemetry stale")
                if not supports_action(current, body.action):
                    raise HTTPException(409, "Agent capability unsupported")
                if len(current.pending) >= 4 or key in current.pending:
                    raise HTTPException(429, "Busy")
                future = asyncio.get_running_loop().create_future()
                current.pending[key] = future
                await current.send(
                    "command", **body.model_dump(mode="json"), deadline=time.time() + 9
                )
            return await future
    except (TimeoutError, RuntimeError, OSError):
        raise HTTPException(504, "Outcome unknown") from None
    finally:
        if current and future is not None:
            current.pending.pop(key, None)
            if not future.done():
                future.cancel()
            elif not future.cancelled():
                future.exception()


def sample(msg, kind, ids):
    if msg.get("type") != kind or set(msg) != set(ids) | {"type", "snapshot"}:
        raise ValueError("Malformed snapshot")
    snapshot = Snapshot.model_validate(msg["snapshot"])
    if not snapshot.health.updated_at.tzinfo:
        raise ValueError("Timestamp missing timezone")
    age = (datetime.now(UTC) - snapshot.checked_at).total_seconds()
    if not -30 <= age <= 35:
        raise ValueError("Stale snapshot")
    data = snapshot.model_dump(mode="json", by_alias=True)
    if data["network"]["management_route"] is None:
        for key in ("management_route", "management_peer", "management_local"):
            data["network"].pop(key, None)
    return data


@router.websocket("/socket")
async def socket(ws: WebSocket):
    await ws.accept()
    session = None
    devices = get_container().devices
    try:
        node = Identity.model_validate(await asyncio.wait_for(ws.receive_json(), 5))
        key = node.device_id
        ids = {
            "protocol_version": PROTOCOL_VERSION,
            "agent_id": str(node.agent_id),
            "device_id": key,
            "session_id": str(uuid4()),
        }
        session = Session(ws, ids)
        await session.send("hello")
        session.raw = sample(await session.receive(8), "ready", ids)
        session.snapshot = composed(session, node)
        session.last_heartbeat = time.monotonic()
        async with guard:
            old = live.get(key)
            await devices.attach(key, str(node.agent_id), node.name, session.snapshot)
            live[key] = session
            schedule_probe(node, session, devices)
            if old:
                old.cancel()
        await session.send("ready.ack")
        if old:
            await old.ws.close(code=1001)
        expires = time.monotonic() + 30
        while True:
            msg = await session.receive(expires - time.monotonic())
            updated = None
            if msg.get("type") == "heartbeat":
                updated = sample(msg, "heartbeat", ids)
            async with guard:
                if live.get(key) is not session:
                    return
                if msg.get("type") == "command.result":
                    if (
                        set(msg) != set(ids) | {"type", "ok", "command_id", "result"}
                        or type(msg["ok"]) is not bool
                        or not isinstance(msg["result"], dict)
                    ):
                        raise ValueError()
                    cid = str(UUID(str(msg["command_id"])))
                    future = session.pending.get(cid)
                    if future and not future.done():
                        future.set_result(
                            {
                                "command_id": cid,
                                "ok": msg["ok"],
                                "result": msg["result"],
                            }
                        )
                    continue
                if updated is None:
                    raise ValueError("Malformed heartbeat")
                if route_key(updated) != route_key(session.raw):
                    session.route_generation += 1
                    session.probe_key = None
                    session.probe_result = None
                session.raw = updated
                session.snapshot = composed(session, node)
                session.last_heartbeat = time.monotonic()
                expires = session.last_heartbeat + 30
                await devices.attach(
                    key, str(node.agent_id), node.name, session.snapshot
                )
                schedule_probe(node, session, devices)
            await session.send("seen")
    except (
        WebSocketDisconnect,
        TimeoutError,
        ValueError,
        ValidationError,
        RuntimeError,
        OSError,
        KeyError,
    ):
        pass
    finally:
        async with guard:
            if session and live.get(key) is session:
                live.pop(key)
                session.cancel()
                await devices.disconnect_agent(key)
        try:
            await ws.close(code=1008)
        except (RuntimeError, OSError):
            pass


@router.post("/provision")
async def provision(body: Phase):
    return await execute_phase(body)



@router.post("/extensions/execute")
async def extensions_execute(body: ExtensionRequest) -> ExtensionResult:
    return await execute_extension(body)

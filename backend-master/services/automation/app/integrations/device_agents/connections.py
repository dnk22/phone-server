"""Authenticated internal ingress from Core. All mutable presence is process-local."""

import asyncio
import secrets
import time
from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError
from starlette.requests import HTTPConnection

from app.api.schemas import DeviceHealthResponse
from app.core.config import get_settings
from app.dependencies import get_container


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

    async def send(self, kind, **data):
        async with self.lock:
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


@router.get("")
async def snapshots():
    return {key: s.snapshot for key, s in live.items()}


@router.get("/usb")
async def usb():
    return {
        "ids": [d.device_id for d in await get_container().devices.list() if d.adb_usb]
    }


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
    current = live.get(device_id)
    if not current:
        raise HTTPException(409, "Node offline")
    key = str(body.command_id)
    if len(current.pending) >= 4 or key in current.pending:
        raise HTTPException(429, "Busy")
    future = asyncio.get_running_loop().create_future()
    current.pending[key] = future
    try:
        async with asyncio.timeout(10):
            await current.send(
                "command", **body.model_dump(mode="json"), deadline=time.time() + 9
            )
            return await future
    except (TimeoutError, RuntimeError, OSError):
        raise HTTPException(504, "Outcome unknown") from None
    finally:
        current.pending.pop(key, None)


def sample(msg, kind, ids):
    if msg.get("type") != kind or set(msg) != set(ids) | {"type", "snapshot"}:
        raise ValueError("Malformed snapshot")
    snapshot = Snapshot.model_validate(msg["snapshot"])
    if not snapshot.health.updated_at.tzinfo:
        raise ValueError("Timestamp missing timezone")
    return snapshot.model_dump(mode="json", by_alias=True)


@router.websocket("/socket")
async def socket(ws: WebSocket):
    await ws.accept()
    session = None
    devices = get_container().devices
    try:
        node = Identity.model_validate(await asyncio.wait_for(ws.receive_json(), 5))
        key = node.device_id
        ids = dict(
            protocol_version=2,
            agent_id=str(node.agent_id),
            device_id=key,
            session_id=str(uuid4()),
        )
        session = Session(ws, ids)
        await session.send("hello")
        session.snapshot = sample(await session.receive(8), "ready", ids)
        async with guard:
            old = live.get(key)
            await devices.attach(key, str(node.agent_id), node.name, session.snapshot)
            live[key] = session
            if old:
                old.cancel()
        await session.send("ready.ack")
        if old:
            await old.ws.close(code=1001)
        expires = time.monotonic() + 30
        while True:
            msg = await session.receive(expires - time.monotonic())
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
                            dict(command_id=cid, ok=msg["ok"], result=msg["result"])
                        )
                    continue
                session.snapshot = sample(msg, "heartbeat", ids)
                expires = time.monotonic() + 30
                await devices.attach(
                    key, str(node.agent_id), node.name, session.snapshot
                )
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

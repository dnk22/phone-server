"""Read-only target proofs for Core policy mutation; no arbitrary command input."""
import asyncio
import hashlib
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool
from app.core.config import get_settings
from app.core.errors import ServiceError
from app.dependencies import get_container
from app.application.devices.network_policy import policy
from app.integrations.provisioning.target import Gate, Target
from .tailscale_extension import recovery, live_overlay
from .extension_types import BoundTarget

ID = r"^device-[a-f0-9]{20}$"


class Check(BaseModel):
    model_config = ConfigDict(extra="forbid")
    device_id: str = Field(pattern=ID)
    agent_id: UUID
    usb_device_id: str | None = Field(None, pattern=ID)
    recovery: StrictBool = False
    overlay: StrictBool = False
    associate: StrictBool = False


def protected(*ids):
    cfg = get_settings()
    denied = {s.strip() for s in cfg.PROTECTED_DEVICE_IDS.split(",")}
    denied |= {"device-" + hashlib.sha256(s.strip().encode()).hexdigest()[:20]
               for s in cfg.PROTECTED_DEVICE_SERIALS.split(",") if s.strip()}
    return bool(denied.intersection(ids))


def host():
    cfg = get_settings()
    return {"lan_configured": bool(cfg.PHONE_LAN_INTERFACE),
            "overlay_configured": bool(cfg.PHONE_TAILSCALE_POLICY_PATH and cfg.PHONE_TAILSCALE_CLI),
            "discovery_configured": bool(cfg.PHONE_DISCOVERY_ENABLED)}


async def status(device_id):
    try:
        dev = await get_container().devices.get(device_id)
    except ServiceError:
        return {"protected": protected(device_id), "bound": False, "effective": {}}
    if not dev.agent or not dev.agent.fresh():
        return {"protected": protected(device_id, dev.expected_usb_id), "bound": False, "effective": {}}
    lan, ls, lv = policy.decision(device_id, dev.agent.agent_id, "lan")
    wan, ws, wv = policy.decision(device_id, dev.agent.agent_id, "wan")
    if not host()["lan_configured"]:
        lan, ls = False, "host_disabled"
    if not host()["overlay_configured"]:
        wan, ws = False, "host_disabled"
    return {"protected": protected(device_id, dev.expected_usb_id),
            "bound": True, "effective": {"lan_allowed": lan, "wan_stream_allowed": wan,
                          "lan_source": ls, "wan_source": ws,
                          "applied_revision": lv if lv == wv else None,
                          "observed_at": policy.observed_at}}


async def candidates():
    registry = get_container().devices
    links = await registry.usb_identities()
    devices = {d.device_id: d for d in await registry.list()}
    return {"items": [{"usb_device_id": raw, "name": devices[canon].name, "model": devices[canon].model}
                      for raw, canon in links.items() if canon in devices
                      and raw == canon and not protected(raw, canon)][:256]}


async def check(body):
    result = {"protected": protected(body.device_id, body.usb_device_id),
              "bound": False, "recovery": False, "overlay": False}
    if result["protected"]:
        return result
    registry = get_container().devices
    try:
        dev = await registry.get(body.device_id)
    except ServiceError:
        return result
    agent = dev.agent
    if not agent or not agent.fresh() or agent.agent_id != str(body.agent_id):
        return result
    if protected(dev.device_id, dev.expected_usb_id):
        result["protected"] = True
        return result
    if not body.associate and body.usb_device_id != dev.expected_usb_id:
        return result
    if body.associate:
        links = await registry.usb_identities()
        target = links.get(body.usb_device_id)
        if target not in (body.device_id, body.usb_device_id):
            return result
        try:
            usb_dev = await registry.get(target)
            if not usb_dev.adb_usb or protected(target, body.usb_device_id):
                return result
            await asyncio.to_thread(Target, usb_dev.adb_usb.serial, usb_dev.physical_id, target)
        except (ServiceError, Gate, OSError, ValueError):
            return result
    result["bound"] = True
    if body.overlay:
        target = BoundTarget(dev.device_id, "agent", "0"*64, None, str(body.agent_id), agent, dev)
        result["overlay"] = await asyncio.to_thread(live_overlay, target)
    if body.recovery and dev.adb_usb and dev.physical_id and body.usb_device_id == dev.expected_usb_id:
        try:
            usb = await asyncio.to_thread(Target, dev.adb_usb.serial, dev.physical_id, dev.device_id)
            result["recovery"] = await asyncio.to_thread(recovery, usb)
        except (Gate, OSError, ValueError):
            pass
    # Any detach/rebind while the proof was produced invalidates it.
    if dev.agent is None or not dev.agent.fresh() or dev.agent.agent_id != str(body.agent_id):
        result.update(bound=False, recovery=False, overlay=False)
    return result

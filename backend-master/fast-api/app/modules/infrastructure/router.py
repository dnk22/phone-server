from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization.dependencies import require_permission, require_system_admin
from app.database.session import get_db_session
from app.integrations.stream.client import optional_stream_status
from app.modules.automation.schemas import AutomationDeviceHealth
from app.modules.identity.dependencies import AuthContext

from .definitions import CONTROL, LOGS, VIEW
from .deployments import router as deployments_router
from .extensions import router as extensions_router
from .network_policy import router as network_router
from .enrollment import event, issue, lock_identity
from .models import audit, jobs, nodes, tickets
from .transport import request

router = APIRouter(prefix="/infrastructure", tags=["Infrastructure"])
DB = Annotated[AsyncSession, Depends(get_db_session)]
Admin = Annotated[AuthContext, Depends(require_system_admin())]
View = Annotated[AuthContext, Depends(require_permission(VIEW))]
Control = Annotated[AuthContext, Depends(require_permission(CONTROL))]
Logs = Annotated[AuthContext, Depends(require_permission(LOGS))]
Device = Annotated[str, Path(pattern=r"^device-[a-f0-9]{20}$")]


class Invite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    usb_device_id: str | None = Field(None, pattern=r"^device-[a-f0-9]{20}$")


class Ticket(BaseModel):
    device_id: str
    token: str
    expires_at: datetime


class NodeSnapshot(BaseModel):
    checked_at: datetime
    device: dict
    network: dict
    health: AutomationDeviceHealth | None
    services: dict | None


class Sample(BaseModel):
    source: Literal["agent", "adb"]
    measured_at: datetime


class CapabilityObservation(BaseModel):
    state: Literal["ready", "unavailable", "unknown", "stale"]
    transport: str | None = None
    observed_at: datetime | None = None
    reason: str | None = None


class Connectivity(BaseModel):
    management: CapabilityObservation
    ssh: CapabilityObservation
    usb: CapabilityObservation
    lan: CapabilityObservation
    tailscale: CapabilityObservation
    stream_target: CapabilityObservation
    stream_service: Literal["ready", "unavailable", "unknown"] = "unknown"
    capture_transport: str | None = None


class Node(BaseModel):
    device_id: str
    agent_id: UUID | None
    agent_connected: bool
    installation: Literal["installed", "unknown", "removed"]
    enrollment: Literal["enrolled", "revoked", "unregistered"]
    usb_seen: datetime | None
    resolution: str | None
    stream_available: bool
    connectivity: Connectivity | None = None
    samples: dict[str, Sample]
    diagnostic: str | None
    name: str
    online: bool | None
    last_seen: datetime | None
    revoked_at: datetime | None
    stale: bool
    snapshot: NodeSnapshot | None


class Result(BaseModel):
    command_id: UUID
    ok: bool
    result: dict


@router.post("/invitations", operation_id="inviteAgent")
async def invite(body: Invite, db: DB, admin: Admin, response: Response) -> Ticket:
    await lock_identity(db)
    if body.usb_device_id and body.usb_device_id not in (await request("/usb"))["ids"]:
        raise HTTPException(409, "Select a connected USB device")
    response.headers["Cache-Control"] = "no-store"
    return Ticket(**await issue(db, admin.user_id, body.usb_device_id))


@router.post("/nodes/{device_id}/reissue", operation_id="reissueAgent")
async def reissue(
    device_id: Device, db: DB, admin: Admin, response: Response
) -> Ticket:
    await lock_identity(db)
    if not await db.scalar(
        select(nodes.c.agent_id)
        .where(nodes.c.device_id == device_id, nodes.c.revoked_at.is_not(None))
        .with_for_update()
    ):
        raise HTTPException(409, "Revoke the installation first")
    response.headers["Cache-Control"] = "no-store"
    return Ticket(**await issue(db, admin.user_id, device_id, renew=True))


@router.post("/nodes/{device_id}/revoke", operation_id="revokeAgent")
async def revoke(device_id: Device, db: DB, admin: Admin) -> dict[str, bool]:
    await lock_identity(db)
    stmt = update(nodes).where(
        nodes.c.device_id == device_id, nodes.c.revoked_at.is_(None)
    )
    result = await db.execute(
        stmt.values(credential_digest=None, revoked_at=datetime.now(UTC))
    )
    if not result.rowcount:
        raise HTTPException(404, "Active node not found")
    await db.execute(
        update(tickets)
        .where(
            tickets.c.device_id == device_id,
            (tickets.c.claim.is_(None) | (tickets.c.claim == "renew")),
        )
        .values(expires_at=datetime.now(UTC))
    )
    await db.execute(event(device_id, "revoke", admin.user_id))
    await db.commit()
    try:
        await request("/" + device_id + "/disconnect", {})
    except HTTPException:
        pass
    return {"revoked": True}


async def inventory(db, device_id=None):
    query = select(
        nodes.c.device_id,
        nodes.c.agent_id,
        nodes.c.name,
        nodes.c.last_seen,
        nodes.c.revoked_at,
    )
    if device_id:
        query = query.where(nodes.c.device_id == device_id)
    rows = (await db.execute(query.order_by(nodes.c.name))).mappings().all()
    try:
        live = await request("/inventory")
    except HTTPException:
        live = None
    # This check does not affect Agent/USB presence or provisioning.
    stream = await optional_stream_status() if live else None
    result = compose(rows, live, device_id)
    for node in result:
        if node.connectivity:
            node.connectivity.stream_service = "ready" if stream and stream.ready else "unavailable"
            node.connectivity.capture_transport = stream.transports.get(node.device_id) if stream and stream.ready else None
    if stream is None or not stream.ready:
        for node in result:
            node.stream_available = False
            if node.snapshot:
                capabilities = node.snapshot.device.get("capabilities")
                if isinstance(capabilities, dict):
                    node.snapshot.device["capabilities"] = dict(capabilities, screen_stream=False)
    if result:
        # An observed local install remains meaningful while the Agent is disconnected.
        history = (
            await db.execute(
                select(jobs.c.device_id, jobs.c.operation, jobs.c.groups, jobs.c.state)
                .where(
                    jobs.c.device_id.in_([n.device_id for n in result]),
                    jobs.c.step == 3,
                    jobs.c.operation != "extension",
                )
                .distinct(jobs.c.device_id)
                .order_by(jobs.c.device_id, jobs.c.created_at.desc())
            )
        ).all()
        latest = {j.device_id: j for j in history}
        for node in result:
            job = latest.get(node.device_id)
            if job and job.operation == "uninstall" and job.state == "completed":
                node.installation = "removed"
            elif (
                job
                and job.operation != "uninstall"
                and job.groups[2] in ("completed", "skipped")
            ):
                node.installation = "installed"
    return result


def fresh(value, limit):
    if not value:
        return False
    age = (datetime.now(UTC) - datetime.fromisoformat(value)).total_seconds()
    return -30 <= age <= limit


def _field_merge(agent_group, adb_group):
    """Fill only None fields of the Agent group from ADB; never overwrite a
    measured Agent value, never fabricate, and preserve zero vs None."""
    if not isinstance(agent_group, dict) or not isinstance(adb_group, dict):
        return agent_group
    merged = dict(agent_group)
    for field, value in adb_group.items():
        if merged.get(field) is None and value is not None:
            merged[field] = value
    return merged


def measurements(agent, usb):
    samples = {}
    health = None
    agent_data = agent and agent.get("health")
    adb_data = usb and usb.get("health")
    if agent_data and not fresh(agent_data["updated_at"], 35):
        agent_data = None
    if adb_data and not fresh(adb_data["updated_at"], 35):
        adb_data = None
    if agent_data:
        health = dict(agent_data)
    elif adb_data:
        health = dict(adb_data)
    if health is None:
        return None, samples
    for key in ("battery", "memory", "cpu", "storage"):
        agent_group = agent_data.get(key) if agent_data else None
        adb_group = adb_data.get(key) if adb_data else None
        if agent_group is None and adb_group is None:
            continue
        if agent_group is not None and adb_group is not None:
            health[key] = _field_merge(agent_group, adb_group)
            used_agent = any(
                v is not None for v in agent_group.values()
            ) if isinstance(agent_group, dict) else bool(agent_group)
            source = "agent" if used_agent else "adb"
            measured = (
                agent_data["updated_at"]
                if source == "agent"
                else adb_data["updated_at"]
            )
        elif agent_group is not None:
            health[key] = agent_group
            source, measured = "agent", agent_data["updated_at"]
        else:
            health[key] = adb_group
            source, measured = "adb", adb_data["updated_at"]
        if isinstance(health[key], dict) and all(
            v is None for v in health[key].values()
        ):
            continue
        samples[key] = Sample(source=source, measured_at=measured)
    if health.get("uptime_seconds") is None and adb_data:
        health["uptime_seconds"] = adb_data.get("uptime_seconds")
    if health.get("uptime_seconds") is not None:
        samples["uptime_seconds"] = Sample(
            source="agent" if agent_data and agent_data.get("uptime_seconds") is not None else "adb",
            measured_at=(agent_data or adb_data)["updated_at"],
        )
    return health, samples


def compose(rows, live, selected=None):
    records = {r["device_id"]: dict(r) for r in rows}
    items = (live or {}).get("items", {})
    discovery = (live or {}).get("discovery", {})
    diagnostic = None
    if live is None:
        diagnostic = "Live inventory unavailable"
    elif discovery.get("unauthorized_devices"):
        diagnostic = "Unlock the USB device and approve debugging locally"
    elif discovery.get("status") == "degraded":
        diagnostic = "USB discovery unavailable"
    result = []
    for key in dict.fromkeys([*records, *items]):
        if selected and key != selected:
            continue
        entry = items.get(key, {})
        usb = entry.get("usb")
        if usb and not fresh(usb["seen"], 12):
            usb = None
        row = records.get(key)
        if not row:
            if not usb:
                continue
            row = {
                "device_id": key,
                "name": usb["name"],
                "agent_id": None,
                "last_seen": None,
                "revoked_at": None,
            }
        agent = (
            entry.get("agent") if row["agent_id"] and not row["revoked_at"] else None
        )
        if agent and not fresh(agent["checked_at"], 35):
            agent = None
        health, samples = measurements(agent, usb)
        snapshot = None
        if agent:
            snapshot = dict(agent, health=health)
            if usb:
                info = dict(agent["device"])
                for field in ("model", "arch", "android_version"):
                    if not info.get(field):
                        info[field] = usb.get(field)
                snapshot["device"] = info
        elif usb:
            snapshot = {
                "checked_at": usb["seen"],
                "health": health,
                "services": None,
                "device": {
                    "model": usb["model"],
                    "arch": usb["arch"],
                    "version": None,
                    "android_version": usb["android_version"],
                    "link": "usb",
                    "capabilities": {"screen_stream": entry["stream"]},
                },
                "network": {
                    "active_address": usb["ip"],
                    "interfaces": {},
                    "ssh_port": None,
                },
            }
        result.append(
            Node(
                **row,
                snapshot=snapshot,
                samples=samples,
                diagnostic=diagnostic,
                online=bool(snapshot) if live is not None else None,
                stale=not snapshot,
                agent_connected=bool(agent),
                installation="installed" if agent else "unknown",
                enrollment="revoked"
                if row["revoked_at"]
                else "enrolled"
                if row["agent_id"]
                else "unregistered",
                usb_seen=usb and usb["seen"],
                resolution=usb and usb["resolution"],
                stream_available=bool(snapshot and entry.get("stream")),
                connectivity=entry.get("connectivity") if snapshot else None,
            )
        )
    return result


@router.get("/nodes", operation_id="listNodes")
async def listing(db: DB, user: View) -> list[Node]:
    return await inventory(db)


@router.get("/nodes/{device_id}", operation_id="getNode")
async def detail(device_id: Device, db: DB, user: View) -> Node:
    result = await inventory(db, device_id)
    if not result:
        raise HTTPException(404, "Unknown node")
    return result[0]


@router.get("/nodes/{device_id}/audit", operation_id="nodeAudit")
async def history(device_id: Device, db: DB, admin: Admin) -> list[dict]:
    return [
        dict(row)
        for row in (
            await db.execute(
                select(audit)
                .where(audit.c.device_id == device_id)
                .order_by(audit.c.created_at.desc())
                .limit(50)
            )
        ).mappings()
    ]


async def command(db, actor, device_id, action, params):
    if not await db.scalar(
        select(nodes.c.agent_id).where(
            nodes.c.device_id == device_id, nodes.c.revoked_at.is_(None)
        )
    ):
        raise HTTPException(404, "Active node not found")
    cid = uuid4()
    await db.execute(event(device_id, action, actor, "pending", cid))
    await db.commit()
    outcome = "unknown"
    try:
        raw = await request(
            "/" + device_id + "/dispatch",
            {"action": action, "params": params, "command_id": str(cid)},
        )
        result = Result.model_validate(raw)
        if result.command_id != cid:
            raise HTTPException(502, "Unexpected response")
        if result.ok and action == "logs.tail":
            lines = result.result.get("lines")
            if (
                not isinstance(lines, list)
                or len(lines) > params["lines"]
                or any(not isinstance(line, str) or len(line) > 256 for line in lines)
            ):
                raise HTTPException(502, "Invalid log result")
            result.result = {"lines": lines}
        if action == "service.restart":
            result.ok = result.ok and result.result.get("listening") is True
        outcome = "ok" if result.ok else "failed"
        return result
    except HTTPException as exc:
        outcome = f"error-{exc.status_code}"
        raise
    finally:
        await db.execute(update(audit).where(audit.c.id == cid).values(outcome=outcome))
        await db.commit()


@router.get("/nodes/{device_id}/logs", operation_id="nodeLogs")
async def logs(
    device_id: Device,
    db: DB,
    user: Logs,
    response: Response,
    service: Literal["sshd", "device-agent"] = "device-agent",
    lines: Annotated[int, Field(ge=1, le=100)] = 40,
) -> Result:
    response.headers["Cache-Control"] = "no-store"
    return await command(
        db, user.user_id, device_id, "logs.tail", {"service": service, "lines": lines}
    )


@router.post("/nodes/{device_id}/restart-ssh", operation_id="restartNodeSSH")
async def restart(device_id: Device, db: DB, user: Control) -> Result:
    if await db.scalar(
        select(jobs.c.id).where(jobs.c.active, jobs.c.device_id == device_id)
    ):
        raise HTTPException(409, "Deployment in progress")
    return await command(
        db, user.user_id, device_id, "service.restart", {"service": "sshd"}
    )


@router.post("/nodes/{device_id}/inspect/{action}", operation_id="inspectNode")
async def inspect_node(
    device_id: Device,
    action: Literal[
        "device.info",
        "device.health",
        "network.status",
        "service.list",
        "service.status",
        "agent.version",
    ],
    db: DB,
    user: View,
    service: Literal["sshd", "device-agent"] = "device-agent",
) -> Result:
    return await command(
        db,
        user.user_id,
        device_id,
        action,
        {"service": service} if action == "service.status" else {},
    )


router.include_router(deployments_router)
router.include_router(extensions_router)
router.include_router(network_router)

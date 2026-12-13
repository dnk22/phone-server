from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization.dependencies import require_permission, require_system_admin
from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext
from app.modules.automation.schemas import AutomationDeviceHealth

from .definitions import CONTROL, LOGS, VIEW
from .enrollment import event, issue, lock_identity
from .models import audit, nodes, tickets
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
    health: AutomationDeviceHealth
    services: dict


class Node(BaseModel):
    device_id: str
    agent_id: UUID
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
        live = await request("")
    except HTTPException:
        live = None
    result = []
    for row in rows:
        snapshot = (
            live.get(row["device_id"]) if live and not row["revoked_at"] else None
        )
        stale = True
        if snapshot:
            age = (
                datetime.now(UTC) - datetime.fromisoformat(snapshot["checked_at"])
            ).total_seconds()
            stale = not -30 <= age <= 35
        result.append(
            Node(
                **row,
                online=bool(snapshot) if live is not None else None,
                snapshot=snapshot,
                stale=stale,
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
            dict(action=action, params=params, command_id=str(cid)),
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
        db, user.user_id, device_id, "logs.tail", dict(service=service, lines=lines)
    )


@router.post("/nodes/{device_id}/restart-ssh", operation_id="restartNodeSSH")
async def restart(device_id: Device, db: DB, user: Control) -> Result:
    return await command(
        db, user.user_id, device_id, "service.restart", dict(service="sshd")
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

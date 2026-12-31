"""Master-owned USB associations. No physical identity claim from an Agent."""

import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.session import get_db_session
from app.core.exceptions import AppException
from app.integrations.stream.client import get_stream_client

from .enrollment import event, lock_identity
from .models import jobs, nodes
from .transport import request
from .admission import reserve

router = APIRouter()


async def bind_usb(db: AsyncSession, device_id: str, usb_device_id: str) -> bool:
    """Local operator has verified the physical device and stopped its streams."""
    async with reserve(db, device_id, usb_device_id, operation="usb-association"):
        return await bind_reserved_usb(db, device_id, usb_device_id)


async def bind_reserved_usb(db, device_id, usb_device_id, *, expected_agent_id=None):
    live = await request("/usb")
    observed = live.get("raw_ids", {})
    if usb_device_id not in observed:
        raise HTTPException(409, "USB device must be connected and authorized")
    if get_settings().STREAM_SERVICE_ENABLED:
        try:
            status = await get_stream_client().status()
        except AppException:
            raise HTTPException(503, "Cannot verify stream state before USB linking") from None
        if set(status.busy_ids) & {device_id, observed[usb_device_id]}:
            raise HTTPException(409, "Stop active streams before linking")
    if any(
        raw != usb_device_id and target == device_id for raw, target in observed.items()
    ):
        raise HTTPException(409, "Node already has another USB device attached")

    await lock_identity(db)
    if await db.scalar(
        select(jobs.c.id).where(
            jobs.c.active, jobs.c.device_id.in_([device_id, usb_device_id])
        )
    ):
        raise HTTPException(409, "Finish provisioning before linking")
    node = (
        await db.execute(
            select(nodes.c.device_id, nodes.c.usb_device_id, nodes.c.agent_id)
            .where(nodes.c.device_id == device_id, nodes.c.revoked_at.is_(None))
            .with_for_update()
        )
    ).first()
    if not node:
        raise HTTPException(404, "Active enrolled node not found")
    if expected_agent_id is not None and node.agent_id != expected_agent_id:
        raise HTTPException(409, "Enrolled identity changed")
    if node.usb_device_id == usb_device_id:
        return False
    if node.usb_device_id:
        raise HTTPException(409, "Node already linked to a different USB identity")
    if await db.scalar(
        select(nodes.c.device_id).where(
            nodes.c.device_id != device_id,
            (nodes.c.device_id == usb_device_id)
            | (nodes.c.usb_device_id == usb_device_id),
        )
    ):
        raise HTTPException(409, "USB identity belongs to another node")
    await db.execute(
        update(nodes)
        .where(nodes.c.device_id == device_id)
        .values(usb_device_id=usb_device_id)
    )
    await db.execute(event(device_id, "usb.bind"))
    return True


@router.get("/internal/agent-usb-links", include_in_schema=False)
async def links(
    req: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, str]:
    # Core's internal service token is distinct from Agent and user credentials.
    key = get_settings().AGENT_INTERNAL_KEY
    if (
        not req.client
        or req.client.host not in ("127.0.0.1", "::1")
        or len(key) < 32
        or not secrets.compare_digest(
            req.headers.get("authorization", "").encode(), b"Bearer " + key.encode()
        )
    ):
        raise HTTPException(401, "Unauthorized")
    response.headers["Cache-Control"] = "no-store"
    rows = await db.execute(
        select(nodes.c.usb_device_id, nodes.c.device_id).where(
            nodes.c.usb_device_id.is_not(None)
        )
    )
    # Revoked credentials do not release a physical association.
    return {usb: device for usb, device in rows}

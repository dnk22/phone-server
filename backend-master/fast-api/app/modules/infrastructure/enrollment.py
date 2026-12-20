import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings

from .models import audit, nodes, tickets


def digest(value: str):
    return hashlib.sha256(value.encode()).hexdigest()


def event(device_id, action, actor=None, outcome="ok", command=None):
    return audit.insert().values(
        id=command or uuid4(),
        device_id=device_id,
        actor=actor,
        action=action,
        outcome=outcome,
    )


async def lock_identity(db):
    # Serialize claims and USB bindings to protect the two identity namespaces.
    await db.execute(text("SELECT pg_advisory_xact_lock(612130011)"))


async def issue(db, actor, device_id=None, *, renew=False):
    usb_device_id = device_id if not renew else None
    if usb_device_id and await db.scalar(
        select(nodes.c.device_id).where(
            (nodes.c.device_id == usb_device_id) | (nodes.c.usb_device_id == usb_device_id)
        )
    ):
        raise HTTPException(409, "USB device already enrolled or linked")
    # One live unclaimed ticket per target: callers hold lock_identity, so
    # concurrent issues serialize and cannot mint duplicate tickets.
    if device_id and await db.scalar(
        select(tickets.c.digest)
        .where(
            tickets.c.device_id == device_id,
            tickets.c.claim.is_(None),
            tickets.c.expires_at > datetime.now(UTC),
        )
        .limit(1)
    ):
        raise HTTPException(409, "A live invitation already exists for this device")
    device_id = device_id or "device-" + secrets.token_hex(10)
    token = secrets.token_urlsafe(32)
    expires = datetime.now(UTC) + timedelta(minutes=10)
    await db.execute(
        tickets.insert().values(
            digest=digest(token),
            device_id=device_id,
            expires_at=expires,
            usb_device_id=usb_device_id,
            claim="renew" if renew else None,
        )
    )
    await db.execute(event(device_id, "invite", actor))
    await db.commit()
    return dict(token=token, device_id=device_id, expires_at=expires)


async def claim(db, token, body):
    await lock_identity(db)
    ticket = (
        await db.execute(
            select(tickets).where(tickets.c.digest == digest(token)).with_for_update()
        )
    ).first()
    if not ticket or ticket.expires_at <= datetime.now(UTC):
        raise HTTPException(401, "Invalid or expired invitation")
    proof = digest(f"{body.agent_id}:{body.proof}:{body.name}")
    # Derive exactly the same response only for a retry with the original private proof.
    credential = hmac.digest(
        get_settings().JWT_SECRET_KEY.encode(),
        f"agent-v2:{token}:{proof}".encode(),
        "sha256",
    ).hex()
    if ticket.claim and ticket.claim != "renew":
        active = await db.scalar(
            select(nodes.c.agent_id).where(
                nodes.c.credential_digest == digest(credential)
            )
        )
        if not secrets.compare_digest(ticket.claim, proof) or active != body.agent_id:
            raise HTTPException(409, "Invitation already claimed")
    else:
        try:
            values = dict(name=body.name, credential_digest=digest(credential))
            if ticket.claim == "renew":
                restored = await db.execute(
                    update(nodes)
                    .where(
                        nodes.c.device_id == ticket.device_id,
                        nodes.c.agent_id == body.agent_id,
                        nodes.c.revoked_at.is_not(None),
                    )
                    .values(**values, revoked_at=None)
                )
                if not restored.rowcount:
                    raise HTTPException(409, "Wrong or active installation")
            else:
                # An invitation issued before an administrator linked this USB
                # identity cannot create a second enrolled node afterwards.
                if await db.scalar(
                    select(nodes.c.device_id).where(
                        nodes.c.usb_device_id == ticket.device_id
                    )
                ):
                    raise HTTPException(409, "USB device already linked")
                await db.execute(
                    nodes.insert().values(
                        device_id=ticket.device_id,
                        agent_id=body.agent_id,
                        usb_device_id=ticket.usb_device_id,
                        **values,
                    )
                )
            await db.execute(
                update(tickets)
                .where(tickets.c.digest == ticket.digest)
                .values(claim=proof)
            )
            await db.execute(event(ticket.device_id, "enroll"))
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(
                409, "Device or installation already enrolled"
            ) from None
    return dict(
        device_id=ticket.device_id,
        agent_id=body.agent_id,
        credential=credential,
        ws_path="/ws/v1/device-agents",
    )

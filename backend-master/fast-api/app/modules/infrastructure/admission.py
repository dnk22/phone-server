"""Short transaction admission plus durable, fail-closed operation reservation."""
from contextlib import asynccontextmanager
from dataclasses import dataclass
import logging
import time
from uuid import uuid4

from sqlalchemy import delete, select, text
from fastapi import HTTPException

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.observability import request_id
from app.integrations.stream.client import get_stream_client
from .models import admission_reservations as reservations, jobs

logger = logging.getLogger("uvicorn.error").getChild("admission")


async def lock_node(db, *device_ids):
    # Sorted order for linking both identities. Try, do not retain a queued lock.
    for key in sorted(set(device_ids)):
        if not await db.scalar(text("SELECT pg_try_advisory_xact_lock(hashtextextended(:key, 612300017))"),
                               {"key": key}):
            raise HTTPException(409, "Node admission busy; recheck")


@dataclass
class Admission:
    # A dispatched mutation with unknown outcome must be reconciled by the
    # operator, not automatically unlocked/replayed after a timeout.
    uncertain: bool = False


@asynccontextmanager
async def reserve(db, *device_ids, operation):
    ids = sorted(set(device_ids))
    if not ids or any(not key or len(key) > 40 for key in ids):
        raise HTTPException(422, "Invalid admission target")
    token = uuid4()
    started = time.monotonic()
    await lock_node(db, *ids)
    if await db.scalar(select(reservations.c.reservation_id).where(reservations.c.device_id.in_(ids)).limit(1)):
        raise HTTPException(409, "Node admission busy or awaiting recovery; recheck")
    await db.execute(reservations.insert(), [
        dict(device_id=key, reservation_id=token, operation=operation) for key in ids
    ])
    await db.commit()
    logger.info("admission_reserved request_id=%s operation=%s reservation_id=%s transaction_ms=%.1f",
                request_id.get(), operation, token, (time.monotonic() - started) * 1000)
    admission = Admission()
    try:
        yield admission
    except BaseException:
        await db.rollback()
        raise
    else:
        await db.commit()
    finally:
        if admission.uncertain:
            logger.warning("admission_retained request_id=%s operation=%s reservation_id=%s", request_id.get(), operation, token)
        else:
            # The reservation stays intact if cleanup fails or the process dies.
            # Release only our own rows, never another admission's reservation.
            await db.execute(delete(reservations).where(reservations.c.reservation_id == token))
            await db.commit()
            logger.info("admission_released request_id=%s operation=%s reservation_id=%s duration_ms=%.1f",
                        request_id.get(), operation, token, (time.monotonic() - started) * 1000)


async def no_jobs(db, *ids):
    if await db.scalar(select(jobs.c.id).where(jobs.c.active, jobs.c.device_id.in_(ids))):
        raise HTTPException(409, "Finish active deployment first")


async def no_stream(*ids):
    if not get_settings().STREAM_SERVICE_ENABLED:
        return
    try:
        state = await get_stream_client().status()
    except AppException:
        raise HTTPException(503, "Stream cleanup cannot be verified") from None
    if set(ids) & set(state.busy_ids):
        raise HTTPException(409, "Stop active streams and recheck")

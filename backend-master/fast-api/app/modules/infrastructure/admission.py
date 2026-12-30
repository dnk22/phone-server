"""Shared DB transaction fence, held through Stream acquisition or write commit."""
from sqlalchemy import select, text
from fastapi import HTTPException

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.integrations.stream.client import get_stream_client
from .models import jobs


async def lock_node(db, *device_ids):
    # Sorted order for linking both identities. Try, do not retain a queued lock.
    for key in sorted(set(device_ids)):
        if not await db.scalar(text("SELECT pg_try_advisory_xact_lock(hashtextextended(:key, 612300017))"),
                               {"key": key}):
            raise HTTPException(409, "Node admission busy; recheck")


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

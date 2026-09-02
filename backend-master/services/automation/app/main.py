from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from app.api.devices.router import router as devices_router
from app.api.streams.router import router as streams_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.dependencies import close_container, get_container

logger = logging.getLogger(__name__)


async def monitor_heartbeats() -> None:
    settings = get_settings()
    while True:
        await asyncio.sleep(settings.WORKER_HEARTBEAT_INTERVAL_SECONDS)
        stale_workers = await get_container().devices.stale_agents(
            settings.WORKER_OFFLINE_AFTER_SECONDS
        )
        for worker_id in stale_workers:
            logger.warning(
                "Worker heartbeat expired.",
                extra={"worker_id": worker_id, "connection_state": "offline"},
            )
            await get_container().connections.close(worker_id, "heartbeat expired")
            await get_container().devices.disconnect_agent(worker_id)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    get_container().adb_discovery.start()
    heartbeat_monitor = asyncio.create_task(monitor_heartbeats())
    try:
        yield
    finally:
        heartbeat_monitor.cancel()
        with suppress(asyncio.CancelledError):
            await heartbeat_monitor
        await close_container()


def create_app() -> FastAPI:
    app = FastAPI(title="Automation Service", version="0.1.0", lifespan=lifespan)
    register_exception_handlers(app)
    app.include_router(devices_router)
    app.include_router(streams_router)

    @app.get("/health")
    async def health() -> dict[str, object]:
        return {
            "service": "automation",
            "status": "ok",
            "capabilities": {"adb": get_container().adb_discovery.status()},
        }

    return app


app = create_app()

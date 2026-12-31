from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from app.core.observability import RequestTrace

from app.api.devices.router import router as devices_router
from app.api.stream_targets import router as stream_targets_router
from app.core.errors import register_exception_handlers
from app.dependencies import close_container, get_container
from app.integrations.device_agents.connections import router as node_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    container = get_container()
    container.adb_discovery.start()
    container.reachability.start(container.devices)
    try:
        yield
    finally:
        await close_container()


def create_app() -> FastAPI:
    app = FastAPI(title="Automation Service", version="0.1.0", lifespan=lifespan)
    app.add_middleware(RequestTrace, accept_internal=True)
    register_exception_handlers(app)
    app.include_router(devices_router)
    app.include_router(stream_targets_router)
    app.include_router(node_router)

    @app.get("/health")
    async def health() -> dict[str, object]:
        return {
            "service": "automation",
            "status": "ok",
            "capabilities": {"adb": get_container().adb_discovery.status()},
        }

    return app


app = create_app()

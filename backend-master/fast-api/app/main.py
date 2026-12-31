from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from app.core.observability import RequestTrace
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.openapi import OPENAPI_TAGS, configure_openapi
from app.database.engine import dispose_engine
from app.database.session import check_database_connection
from app.integrations.automation import close_automation_client
from app.integrations.multimedia import close_multimedia_client
from app.integrations.stream.client import close_stream_client
from app.modules.infrastructure.transport import close_http_client

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage startup checks and graceful engine shutdown."""
    database_ok = await check_database_connection()
    if not database_ok:
        logger.warning("Database connectivity check failed during startup.")

    yield

    await close_automation_client()
    await close_stream_client()
    await close_http_client()
    await close_multimedia_client()
    await dispose_engine()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        description="Backend API contract for auth, RBAC, catalog, subscriptions, and navigation.",
        debug=settings.APP_DEBUG,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_origin_regex=settings.CORS_ORIGIN_REGEX,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_middleware(RequestTrace)
    register_exception_handlers(app)
    app.include_router(api_router)
    configure_openapi(app)
    return app


app = create_app()

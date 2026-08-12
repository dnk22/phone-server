from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.video_download.router import router as video_download_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.dependencies import close_container, get_container


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    get_container()
    yield
    close_container()


def create_app() -> FastAPI:
    app = FastAPI(title="Multimedia Service", version="0.1.0", lifespan=lifespan)
    register_exception_handlers(app)
    app.include_router(video_download_router)

    @app.get("/health")
    async def health() -> dict[str, object]:
        container = get_container()
        return {
            "status": "ok",
            "yt_dlp": "available",
            "ffmpeg": "available" if container.ffmpeg.is_available() else "unavailable",
        }

    return app


app = create_app()

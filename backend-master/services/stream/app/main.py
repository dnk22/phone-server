from contextlib import asynccontextmanager

from fastapi import FastAPI
from app.core.observability import RequestTrace

from app.api.streams.router import router
from app.core.errors import register_exception_handlers
from app.dependencies import close_container, get_container


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_container()
    try:
        yield
    finally:
        await close_container()


def create_app() -> FastAPI:
    app = FastAPI(title="Stream Service", version="0.1.0", lifespan=lifespan)
    app.add_middleware(RequestTrace, accept_internal=True)
    register_exception_handlers(app)
    app.include_router(router)

    @app.get("/health")
    async def health():
        return {"service": "stream", "status": "ok"}

    return app


app = create_app()

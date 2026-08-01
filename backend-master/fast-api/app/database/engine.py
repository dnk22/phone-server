from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.core.config import get_settings

_engine: AsyncEngine | None = None


def get_engine() -> AsyncEngine:
    """Create and cache the async SQLAlchemy engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        if not settings.DATABASE_URL.startswith("postgresql+asyncpg://"):
            raise ValueError("DATABASE_URL must use the postgresql+asyncpg:// async driver.")
        _engine = create_async_engine(
            settings.DATABASE_URL,
            echo=settings.APP_DEBUG,
            pool_pre_ping=True,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_recycle=settings.DB_POOL_RECYCLE_SECONDS,
            connect_args={"statement_cache_size": 0},
        )
    return _engine


async def dispose_engine() -> None:
    """Dispose the cached engine during application shutdown."""
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None

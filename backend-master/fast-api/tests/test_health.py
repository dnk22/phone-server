from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_health_returns_app_status(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("APP_NAME", "Test API")
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://postgres:password@localhost:5432/postgres")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-with-enough-length")

    from app.core.config import get_settings

    get_settings.cache_clear()

    async def fake_check_database_connection() -> bool:
        return True

    monkeypatch.setattr("app.api.check_database_connection", fake_check_database_connection)
    monkeypatch.setattr("app.main.check_database_connection", fake_check_database_connection)

    from app.main import create_app

    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "app": "Test API",
        "environment": "test",
        "database": "ok",
    }

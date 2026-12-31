from __future__ import annotations

from urllib.parse import quote

import httpx
from app.core.observability import trace_headers
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.core.config import Settings
from app.core.errors import ServiceError
from app.domain.streams.models import StreamTransport


class Target(BaseModel):
    model_config = ConfigDict(extra="forbid")
    transport: StreamTransport
    adb_target: str = Field(min_length=1, max_length=256)
    physical_id: str = Field(min_length=1, max_length=256)


class TargetClient:
    def __init__(self, settings: Settings) -> None:
        self._client = httpx.AsyncClient(
            base_url=settings.AUTOMATION_SERVICE_URL.rstrip("/"),
            headers={"Authorization": "Bearer " + settings.STREAM_SERVICE_TOKEN},
            timeout=settings.STREAM_TARGET_TIMEOUT_SECONDS,
            trust_env=False,
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def resolve(self, device_id: str) -> Target:
        try:
            response = await self._client.post(f"/internal/v1/stream-targets/{quote(device_id, safe='')}", headers=trace_headers())
            payload = response.json()
        except (httpx.RequestError, ValueError) as exc:
            raise ServiceError("AUTOMATION_SERVICE_UNAVAILABLE", "Device target resolution is unavailable.", status_code=503) from exc
        if not response.is_success:
            error = payload.get("error", {}) if isinstance(payload, dict) else {}
            if not isinstance(error, dict):
                error = {}
            raise ServiceError(
                str(error.get("code") or "AUTOMATION_SERVICE_UNAVAILABLE"),
                str(error.get("message") or "Device target resolution failed."),
                status_code=response.status_code,
            )
        try:
            return Target.model_validate(payload)
        except ValidationError as exc:
            raise ServiceError("AUTOMATION_SERVICE_UNAVAILABLE", "Device target response is invalid.", status_code=502) from exc

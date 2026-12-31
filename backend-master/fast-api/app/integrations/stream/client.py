from __future__ import annotations

from functools import lru_cache
from typing import Any
from urllib.parse import urlsplit

import httpx
from app.core.observability import trace_headers
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.core.config import get_settings
from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException


class StreamStatus(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    ready: bool
    states: dict[str, str]
    busy_ids: list[str]
    transports: dict[str, str] = Field(default_factory=dict)


def unavailable(message: str = "Dịch vụ stream hiện không khả dụng.") -> AppException:
    return AppException(code=ErrorCode.STREAM_SERVICE_UNAVAILABLE, message=message, status_code=503)


class StreamServiceClient:
    def __init__(self) -> None:
        settings = get_settings()
        url = settings.STREAM_SERVICE_URL.rstrip("/")
        try:
            parsed = urlsplit(url)
            local = (parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "::1", "localhost")
                     and not parsed.username and not parsed.password and not parsed.path
                     and not parsed.query and not parsed.fragment
                     and (parsed.port is None or parsed.port > 0))
        except ValueError:
            local = False
        self._enabled = (
            settings.STREAM_SERVICE_ENABLED
            and local
            and len(settings.STREAM_SERVICE_TOKEN) >= 32
            and (settings.APP_ENV.lower() != "production" or settings.STREAM_SERVICE_TOKEN != "local-development-stream-service-token-change-me")
        )
        self._client = httpx.AsyncClient(
            base_url=url if self._enabled else "http://127.0.0.1:8302",
            headers={"Authorization": "Bearer " + settings.STREAM_SERVICE_TOKEN},
            timeout=httpx.Timeout(settings.STREAM_SERVICE_TIMEOUT_SECONDS),
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
            trust_env=False,
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def get(self, path: str, *, allow_control: bool = False) -> dict[str, Any]:
        return await self._request("GET", path, params={"allow_control": str(allow_control).lower()})

    async def post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", path, json=payload)

    async def delete(self, path: str) -> None:
        await self._request("DELETE", path)

    async def status(self) -> StreamStatus:
        try:
            status = StreamStatus.model_validate(await self._request("GET", "/internal/v1/status", timeout=2.0))
        except ValidationError as exc:
            raise unavailable("Stream status is invalid.") from exc
        if not status.ready:
            raise unavailable()
        return status

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        if not self._enabled:
            raise unavailable()
        try:
            response = await self._client.request(method, path, headers=trace_headers(), **kwargs)
        except httpx.RequestError as exc:
            raise unavailable() from exc
        if response.status_code == 204:
            return {}
        try:
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("invalid response")
        except ValueError as exc:
            raise AppException(code=ErrorCode.STREAM_SERVICE_UNAVAILABLE, message="Stream response is invalid.", status_code=502) from exc
        if not response.is_success:
            error = payload.get("error")
            if not isinstance(error, dict):
                error = {}
            try:
                code = ErrorCode(error.get("code"))
            except (TypeError, ValueError):
                code = ErrorCode.STREAM_SERVICE_UNAVAILABLE
            raise AppException(
                code=code, message=error.get("message") or "Stream request failed.",
                status_code=response.status_code, field=error.get("field"), details=error.get("details"),
            )
        return payload


@lru_cache
def get_stream_client() -> StreamServiceClient:
    return StreamServiceClient()


async def close_stream_client() -> None:
    if get_stream_client.cache_info().currsize:
        await get_stream_client().close()
        get_stream_client.cache_clear()


async def optional_stream_status(client: StreamServiceClient | None = None) -> StreamStatus | None:
    try:
        return await (client or get_stream_client()).status()
    except AppException:
        # Presence, identity, health and provisioning remain independent.
        return None

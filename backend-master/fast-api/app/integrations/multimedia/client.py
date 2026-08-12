from __future__ import annotations

from functools import lru_cache
from typing import Any

import httpx
from fastapi import status

from app.core.config import get_settings
from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException


class MultimediaServiceClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._client = httpx.AsyncClient(
            base_url=settings.MULTIMEDIA_SERVICE_URL.rstrip("/"),
            timeout=httpx.Timeout(settings.MULTIMEDIA_SERVICE_TIMEOUT_SECONDS),
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def post(self, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self._request("POST", path, json=payload)

    async def get(self, path: str) -> dict[str, Any]:
        return await self._request("GET", path)

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        try:
            response = await self._client.request(method, path, **kwargs)
        except httpx.RequestError as exc:
            raise AppException(
                code=ErrorCode.MULTIMEDIA_SERVICE_UNAVAILABLE,
                message="Dịch vụ multimedia hiện không khả dụng.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            ) from exc

        payload = self._parse_payload(response)
        if response.is_success:
            return payload

        error = payload.get("error") if isinstance(payload, dict) else None
        raw_code = error.get("code") if isinstance(error, dict) else None
        try:
            code = ErrorCode(raw_code)
        except (TypeError, ValueError):
            code = ErrorCode.MULTIMEDIA_SERVICE_UNAVAILABLE
        message = error.get("message") if isinstance(error, dict) else None
        raise AppException(
            code=code,
            message=message or "Dịch vụ multimedia không thể xử lý yêu cầu.",
            status_code=response.status_code,
            field=error.get("field") if isinstance(error, dict) else None,
            details=error.get("details") if isinstance(error, dict) else None,
        )

    @staticmethod
    def _parse_payload(response: httpx.Response) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as exc:
            raise AppException(
                code=ErrorCode.MULTIMEDIA_SERVICE_UNAVAILABLE,
                message="Dịch vụ multimedia trả về dữ liệu không hợp lệ.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc
        if not isinstance(payload, dict):
            raise AppException(
                code=ErrorCode.MULTIMEDIA_SERVICE_UNAVAILABLE,
                message="Dịch vụ multimedia trả về dữ liệu không hợp lệ.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        return payload


@lru_cache
def get_multimedia_client() -> MultimediaServiceClient:
    return MultimediaServiceClient()


async def close_multimedia_client() -> None:
    if get_multimedia_client.cache_info().currsize:
        await get_multimedia_client().close()
        get_multimedia_client.cache_clear()

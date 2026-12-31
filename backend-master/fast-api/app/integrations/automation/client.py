from __future__ import annotations

from functools import lru_cache
from typing import Any, NoReturn

import httpx
from app.core.observability import trace_headers
from fastapi import status

from app.core.config import get_settings
from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException


class AutomationServiceClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._client = httpx.AsyncClient(
            base_url=settings.AUTOMATION_SERVICE_URL.rstrip("/"),
            timeout=httpx.Timeout(settings.AUTOMATION_SERVICE_TIMEOUT_SECONDS),
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
            trust_env=False,
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def get(self, path: str) -> dict[str, Any]:
        return await self._request("GET", path)

    async def post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", path, json=payload)

    async def post_binary(self, path: str) -> httpx.Response:
        response = await self._send("POST", path)
        if response.is_success:
            return response
        self._raise_downstream_error(response)

    async def delete(self, path: str) -> None:
        await self._request("DELETE", path, allow_empty=True)

    async def _request(self, method: str, path: str, *, allow_empty: bool = False, **kwargs: Any) -> dict[str, Any]:
        response = await self._send(method, path, **kwargs)
        if not response.is_success:
            self._raise_downstream_error(response)
        if allow_empty and not response.content:
            return {}
        return self._parse_payload(response)

    async def _send(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            return await self._client.request(method, path, headers=trace_headers(), **kwargs)
        except httpx.RequestError as exc:
            raise AppException(
                code=ErrorCode.AUTOMATION_SERVICE_UNAVAILABLE,
                message="Dịch vụ automation hiện không khả dụng.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            ) from exc

    def _raise_downstream_error(self, response: httpx.Response) -> NoReturn:
        payload = self._parse_payload(response)
        error = payload.get("error") if isinstance(payload, dict) else None
        raw_code = error.get("code") if isinstance(error, dict) else None
        try:
            code = ErrorCode(raw_code)
        except (TypeError, ValueError):
            code = ErrorCode.AUTOMATION_SERVICE_UNAVAILABLE
        raise AppException(
            code=code,
            message=(error.get("message") if isinstance(error, dict) else None)
            or "Dịch vụ automation không thể xử lý yêu cầu.",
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
                code=ErrorCode.AUTOMATION_SERVICE_UNAVAILABLE,
                message="Dịch vụ automation trả về dữ liệu không hợp lệ.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc
        if not isinstance(payload, dict):
            raise AppException(
                code=ErrorCode.AUTOMATION_SERVICE_UNAVAILABLE,
                message="Dịch vụ automation trả về dữ liệu không hợp lệ.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        return payload


@lru_cache
def get_automation_client() -> AutomationServiceClient:
    return AutomationServiceClient()


async def close_automation_client() -> None:
    if get_automation_client.cache_info().currsize:
        await get_automation_client().close()
        get_automation_client.cache_clear()

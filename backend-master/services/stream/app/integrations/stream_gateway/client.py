from __future__ import annotations

from typing import Any

import httpx

from app.core.errors import ServiceError


class StreamGatewayClient:
    def __init__(self, *, base_url: str, internal_token: str, timeout_seconds: float) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={"x-internal-token": internal_token},
            timeout=httpx.Timeout(timeout_seconds),
            trust_env=False,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def create(self, payload: dict[str, object]) -> dict[str, Any]:
        return await self._request("POST", "/internal/v1/stream-sessions", json=payload)

    async def list(self) -> dict[str, Any]:
        return await self._request("GET", "/internal/v1/stream-sessions")

    async def get(self, session_id: str) -> dict[str, Any]:
        return await self._request("GET", f"/internal/v1/stream-sessions/{session_id}")

    async def renew_viewer_lease(self, session_id: str) -> None:
        await self._request(
            "POST",
            f"/internal/v1/stream-sessions/{session_id}/viewer-lease",
        )

    async def refresh_viewer_credentials(
        self,
        session_id: str,
        *,
        viewer_token: str,
        viewer_expires_at: str,
    ) -> None:
        await self._request(
            "PUT",
            f"/internal/v1/stream-sessions/{session_id}/viewer-credentials",
            json={
                "viewer_token": viewer_token,
                "viewer_expires_at": viewer_expires_at,
            },
        )

    async def destroy(self, session_id: str) -> None:
        try:
            await self._request("DELETE", f"/internal/v1/stream-sessions/{session_id}", allow_empty=True)
        except ServiceError as exc:
            if exc.code != "STREAM_SESSION_NOT_FOUND":
                raise

    async def _request(self, method: str, path: str, *, allow_empty: bool = False, **kwargs: Any) -> dict[str, Any]:
        try:
            response = await self._client.request(method, path, **kwargs)
        except httpx.RequestError as exc:
            raise ServiceError("STREAM_GATEWAY_UNAVAILABLE", "Screen stream gateway is unavailable.", status_code=503) from exc
        if response.is_success:
            if allow_empty and not response.content:
                return {}
            try:
                payload = response.json()
                if not isinstance(payload, dict):
                    raise ValueError("invalid response")
            except ValueError as exc:
                raise ServiceError("STREAM_GATEWAY_UNAVAILABLE", "Invalid gateway response.", status_code=502) from exc
            return payload
        try:
            payload = response.json()
            error = payload.get("error", {}) if isinstance(payload, dict) else {}
        except ValueError:
            error = {}
        code = str(error.get("code") or "STREAM_GATEWAY_UNAVAILABLE")
        raise ServiceError(code, str(error.get("message") or "Screen stream gateway request failed."), status_code=response.status_code)

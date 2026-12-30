from __future__ import annotations

import asyncio
import json
from typing import Any

from app.core.errors import ServiceError


class StreamProducerClient:
    def __init__(self, socket_path: str, timeout_seconds: float) -> None:
        self._socket_path = socket_path
        self._timeout_seconds = timeout_seconds

    async def start(self, payload: dict[str, object]) -> dict[str, Any]:
        return await self._request({"command": "START_STREAM", **payload})

    async def stop(self, session_id: str) -> None:
        result = await self._request({"command": "STOP_STREAM", "session_id": session_id})
        if result.get("status") not in ("stopped", "not_active"):
            raise ServiceError("STREAM_PRODUCER_UNAVAILABLE", "Producer cleanup is unconfirmed.", status_code=503)

    async def status(self, session_id: str | None = None) -> dict[str, Any]:
        payload: dict[str, object] = {"command": "GET_STATUS"}
        if session_id is not None:
            payload["session_id"] = session_id
        return await self._request(payload)

    async def _request(self, command: dict[str, object]) -> dict[str, Any]:
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_unix_connection(self._socket_path),
                timeout=self._timeout_seconds,
            )
        except (OSError, TimeoutError) as exc:
            raise ServiceError(
                "STREAM_PRODUCER_UNAVAILABLE",
                "Master screen stream producer is unavailable.",
                status_code=503,
            ) from exc
        try:
            writer.write(json.dumps(command, separators=(",", ":")).encode() + b"\n")
            await writer.drain()
            line = await asyncio.wait_for(reader.readline(), timeout=self._timeout_seconds)
            response = json.loads(line)
            if not isinstance(response, dict):
                raise ValueError("invalid producer response")
            if response.get("status") == "error":
                raise ServiceError(
                    str(response.get("code") or "STREAM_START_FAILED"),
                    str(response.get("message") or "The stream producer could not start the stream."),
                    status_code=409,
                )
            return response
        except (OSError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
            raise ServiceError(
                "STREAM_PRODUCER_UNAVAILABLE",
                "Master screen stream producer returned an invalid response.",
                status_code=503,
            ) from exc
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass

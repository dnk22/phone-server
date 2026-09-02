from __future__ import annotations

import asyncio
import hashlib
import logging
import secrets

from fastapi import WebSocket

from app.core.errors import ServiceError

logger = logging.getLogger(__name__)


class DeviceAgentConnections:
    def __init__(self) -> None:
        self._tokens: dict[str, bytes] = {}
        self._connections: dict[str, WebSocket] = {}
        self._send_locks: dict[str, asyncio.Lock] = {}

    def issue_session(self, worker_id: str) -> str:
        token = secrets.token_urlsafe(32)
        self._tokens[worker_id] = hashlib.sha256(token.encode()).digest()
        return token

    def authenticate(self, token: str) -> str | None:
        actual = hashlib.sha256(token.encode()).digest()
        return next(
            (worker_id for worker_id, expected in self._tokens.items() if secrets.compare_digest(actual, expected)),
            None,
        )

    def attach(self, worker_id: str, websocket: WebSocket) -> None:
        previous = self._connections.get(worker_id)
        if previous is not None:
            asyncio.create_task(previous.close(code=1000, reason="worker reconnected"))
        self._connections[worker_id] = websocket
        self._send_locks.setdefault(worker_id, asyncio.Lock())
        logger.info("Worker connected.", extra={"worker_id": worker_id, "connection_state": "online"})

    def detach(self, worker_id: str, websocket: WebSocket) -> bool:
        if self._connections.get(worker_id) is websocket:
            self._connections.pop(worker_id, None)
            logger.info("Worker disconnected.", extra={"worker_id": worker_id, "connection_state": "offline"})
            return True
        return False

    def connected(self, worker_id: str) -> bool:
        return worker_id in self._connections

    async def close(self, worker_id: str, reason: str) -> None:
        websocket = self._connections.get(worker_id)
        if websocket is not None:
            await websocket.close(code=1001, reason=reason)

    async def send(self, worker_id: str, message: dict[str, object]) -> None:
        websocket = self._connections.get(worker_id)
        if websocket is None:
            raise ServiceError("DEVICE_OFFLINE", "Device Worker is offline.", status_code=409)
        async with self._send_locks.setdefault(worker_id, asyncio.Lock()):
            try:
                await websocket.send_json(message)
            except Exception as exc:
                raise ServiceError("DEVICE_AGENT_UNAVAILABLE", "Device Agent connection is unavailable.", status_code=503) from exc

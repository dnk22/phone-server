from __future__ import annotations

import asyncio
import json
import logging
from contextlib import suppress
from typing import Any

import websockets

from app.core.config import Settings
from app.execution.handlers.messages import WorkerMessageHandler
from app.toolkit.device_info.provider import heartbeat_payload
from app.toolkit.health.collector import DeviceHealthCollector
from app.toolkit.registration.client import Registration

logger = logging.getLogger(__name__)


class WorkerConnection:
    def __init__(self, handler: WorkerMessageHandler, settings: Settings) -> None:
        self._handler = handler
        self._settings = settings
        self._health = DeviceHealthCollector(
            refresh_seconds=settings.health_refresh_seconds,
            storage_refresh_seconds=settings.storage_health_refresh_seconds,
        )

    async def connect(self, registration: Registration) -> None:
        async with websockets.connect(
            registration.websocket_url,
            additional_headers={"authorization": f"Bearer {registration.session_token}"},
            ping_interval=20,
            ping_timeout=20,
        ) as websocket:
            hello = json.loads(await websocket.recv())
            logger.info("Connected to Automation Master.", extra={"worker_id": registration.worker_id})
            if not isinstance(hello, dict) or hello.get("type") != "hello":
                raise RuntimeError("Automation Master did not complete Worker hello")
            await websocket.send(json.dumps({"type": "ready"}, separators=(",", ":")))
            ready_ack = json.loads(await websocket.recv())
            if not isinstance(ready_ack, dict) or ready_ack.get("type") != "ready.ack":
                raise RuntimeError("Automation Master did not acknowledge Worker readiness")
            heartbeat = asyncio.create_task(
                self._heartbeat(websocket, registration.heartbeat_interval_seconds)
            )
            try:
                async for raw in websocket:
                    if not isinstance(raw, str):
                        continue
                    message = json.loads(raw)
                    if not isinstance(message, dict):
                        continue
                    response = await self._handler.handle(message)
                    if response is not None:
                        await websocket.send(json.dumps(response, separators=(",", ":")))
            finally:
                heartbeat.cancel()
                with suppress(asyncio.CancelledError):
                    await heartbeat

    async def _heartbeat(self, websocket: Any, interval: int) -> None:
        while True:
            health = await self._health.snapshot()
            payload = heartbeat_payload(self._settings, health)
            await websocket.send(json.dumps(payload, separators=(",", ":")))
            await asyncio.sleep(interval)

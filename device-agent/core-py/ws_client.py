from __future__ import annotations

import asyncio
import json
import socket
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import websockets

DEFAULT_FARM_WS_URL = 'ws://localhost:8000/ws/farm'


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()


@dataclass
class FarmWsClient:
    websocket_url: str = DEFAULT_FARM_WS_URL
    device_id: str = field(default_factory=lambda: socket.gethostname())
    device_name: str = 'Device Agent'
    ping_ms: int = 25

    async def run(self) -> None:
        while True:
            try:
                async with websockets.connect(self.websocket_url, ping_interval=None) as websocket:
                    await self._serve(websocket)
            except Exception as exc:  # noqa: BLE001
                print(f'[device-agent] reconnecting after error: {exc}')
                await asyncio.sleep(2)

    async def _serve(self, websocket: websockets.WebSocketClientProtocol) -> None:
        config_message = await websocket.recv()
        print(f'[device-agent] config: {config_message}')

        while True:
            status_payload: dict[str, Any] = {
                'type': 'status',
                'device': {
                    'id': self.device_id,
                    'name': self.device_name,
                    'status': 'online',
                    'pingMs': self.ping_ms,
                    'battery': 92,
                    'updatedAt': _now_iso(),
                    'metadata': {
                        'source': 'device-agent/core-py',
                    },
                },
            }
            await websocket.send(json.dumps(status_payload))
            print(f"[device-agent] sent status for {self.device_id}")

            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                print(f'[device-agent] response: {response}')
            except asyncio.TimeoutError:
                pass

            await asyncio.sleep(2)

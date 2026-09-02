from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True, slots=True)
class Registration:
    worker_id: str
    device_id: str
    session_token: str
    websocket_url: str
    heartbeat_interval_seconds: int


async def register(master_url: str, bootstrap_token: str, payload: dict[str, Any]) -> Registration:
    async with httpx.AsyncClient(base_url=master_url, timeout=10) as client:
        response = await client.post(
            "/api/v1/device-agents/register",
            headers={"x-bootstrap-token": bootstrap_token},
            json=payload,
        )
        response.raise_for_status()
        result = response.json()
    return Registration(
        worker_id=str(result["worker_id"]),
        device_id=str(result["device_id"]),
        session_token=str(result["session_token"]),
        websocket_url=str(result["websocket_url"]),
        heartbeat_interval_seconds=int(result["heartbeat_interval_seconds"]),
    )

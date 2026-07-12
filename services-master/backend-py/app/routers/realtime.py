from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..core.state import farm_state

router = APIRouter(tags=['realtime'])


@router.websocket('/ws/desktop')
async def desktop_ws(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            await websocket.send_json({'type': 'snapshot', 'state': farm_state.snapshot()})
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        return


@router.websocket('/ws/farm')
async def farm_ws(websocket: WebSocket) -> None:
    await websocket.accept()
    await websocket.send_json(
        {
            'type': 'config',
            'pingIntervalMs': 2000,
            'strategy': 'adaptive',
        }
    )

    try:
        while True:
            message = await websocket.receive_text()
            try:
                payload = json.loads(message)
            except json.JSONDecodeError:
                continue

            if payload.get('type') == 'status' and isinstance(payload.get('device'), dict):
                record = farm_state.upsert_device(payload['device'])
                await websocket.send_json({'type': 'ack', 'device': record.snapshot()})
            elif payload.get('type') == 'heartbeat':
                await websocket.send_json({'type': 'pong', 'ts': payload.get('ts')})
    except WebSocketDisconnect:
        return

from __future__ import annotations

import logging
import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response, WebSocket, WebSocketDisconnect, status

from app.api.schemas import (
    DeviceListResponse,
    DeviceActionResponse,
    DeviceRegistrationRequest,
    DeviceRegistrationResponse,
    DeviceResponse,
)
from app.core.config import get_settings
from app.core.errors import ServiceError
from app.dependencies import Container, get_container

logger = logging.getLogger(__name__)
router = APIRouter()


def verify_bootstrap_token(x_bootstrap_token: Annotated[str | None, Header()] = None) -> None:
    if not x_bootstrap_token or not secrets.compare_digest(
        x_bootstrap_token,
        get_settings().DEVICE_AGENT_BOOTSTRAP_TOKEN,
    ):
        raise ServiceError("STREAM_UNAUTHORIZED", "Worker bootstrap is unauthorized.", status_code=401)


@router.post(
    "/api/v1/device-agents/register",
    response_model=DeviceRegistrationResponse,
    dependencies=[Depends(verify_bootstrap_token)],
)
async def register_device_agent(
    payload: DeviceRegistrationRequest,
    container: Container = Depends(get_container),
) -> DeviceRegistrationResponse:
    registration = await container.devices.register_agent(**payload.registry_payload())
    token = container.connections.issue_session(registration.worker_id)
    settings = get_settings()
    logger.info(
        "Worker registered.",
        extra={
            "worker_id": registration.worker_id,
            "device_id": registration.device_id,
            "connection_state": "registered",
        },
    )
    return DeviceRegistrationResponse(
        worker_id=registration.worker_id,
        device_id=registration.device_id,
        session_token=token,
        websocket_url=settings.AUTOMATION_WORKER_WS_PUBLIC_URL,
        heartbeat_interval_seconds=settings.WORKER_HEARTBEAT_INTERVAL_SECONDS,
    )


@router.get("/api/v1/devices", response_model=DeviceListResponse)
async def list_devices(container: Container = Depends(get_container)) -> DeviceListResponse:
    devices = await container.devices.list()
    await container.streams.refresh_device_states(devices)
    return DeviceListResponse(items=[DeviceResponse.from_domain(item) for item in devices])


@router.get("/api/v1/devices/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: str, container: Container = Depends(get_container)) -> DeviceResponse:
    device = await container.devices.get(device_id)
    await container.streams.refresh_device_states([device])
    return DeviceResponse.from_domain(device)


@router.post("/api/v1/devices/{device_id}/restart", response_model=DeviceActionResponse)
async def restart_device(
    device_id: str,
    container: Container = Depends(get_container),
) -> DeviceActionResponse:
    await container.device_actions.restart(device_id)
    return DeviceActionResponse(message="Restart command sent")


@router.post("/api/v1/devices/{device_id}/screenshot")
async def capture_device_screenshot(
    device_id: str,
    container: Container = Depends(get_container),
) -> Response:
    screenshot = await container.device_actions.screenshot(device_id)
    return Response(
        content=screenshot.content,
        media_type="image/png",
        headers={
            "Content-Disposition": f'attachment; filename="{screenshot.filename}"',
        },
    )


@router.websocket("/ws/v1/device-agents")
async def device_agent_socket(
    websocket: WebSocket,
    container: Container = Depends(get_container),
) -> None:
    authorization = websocket.headers.get("authorization", "")
    token = authorization.removeprefix("Bearer ").strip()
    worker_id = container.connections.authenticate(token)
    if worker_id is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="unauthorized")
        return
    registration = await container.devices.pending_agent(worker_id)
    await websocket.accept()
    await websocket.send_json(
        {
            "type": "hello",
            "worker_id": worker_id,
            "device_id": registration.device_id,
            "heartbeat_interval_seconds": get_settings().WORKER_HEARTBEAT_INTERVAL_SECONDS,
        }
    )
    try:
        ready = await websocket.receive_json()
        if not isinstance(ready, dict) or ready.get("type") != "ready":
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="ready handshake required")
            return
        device = await container.devices.connect_agent(worker_id)
        container.connections.attach(worker_id, websocket)
        await websocket.send_json({"type": "ready.ack", "device_id": device.device_id})
        while True:
            message = await websocket.receive_json()
            if not isinstance(message, dict) or not isinstance(message.get("type"), str):
                await websocket.send_json({"type": "error", "code": "INVALID_MESSAGE"})
                continue
            await container.devices.apply_agent_message(worker_id, message)
    except WebSocketDisconnect:
        pass
    finally:
        if container.connections.detach(worker_id, websocket):
            await container.devices.disconnect_agent(worker_id)

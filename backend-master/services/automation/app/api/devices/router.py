from __future__ import annotations

import logging

from fastapi import (
    APIRouter,
    Depends,
    Response,
)

from app.api.schemas import (
    DeviceActionResponse,
    DeviceListResponse,
    DeviceResponse,
)
from app.dependencies import Container, get_container

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/api/v1/devices", response_model=DeviceListResponse)
async def list_devices(
    container: Container = Depends(get_container),
) -> DeviceListResponse:
    devices = await container.devices.list()
    await container.streams.refresh_device_states(devices)
    return DeviceListResponse(
        items=[DeviceResponse.from_domain(item) for item in devices]
    )


@router.get("/api/v1/devices/{device_id}", response_model=DeviceResponse)
async def get_device(
    device_id: str, container: Container = Depends(get_container)
) -> DeviceResponse:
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

"""Narrow private contract: resolve canonical device IDs, never caller-supplied ADB targets."""
from __future__ import annotations

import secrets
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.errors import ServiceError
from app.dependencies import Container, get_container
from app.domain.devices.models import StreamTransport


def trusted(request: Request) -> None:
    settings = get_settings()
    key = settings.STREAM_SERVICE_TOKEN
    if (
        not request.client or request.client.host not in ("127.0.0.1", "::1")
        or len(key) < 32
        or (settings.APP_ENV.lower() == "production" and key == "local-development-stream-service-token-change-me")
        or not secrets.compare_digest(request.headers.get("authorization", "").encode(), b"Bearer " + key.encode())
    ):
        raise ServiceError("STREAM_UNAUTHORIZED", "Unauthorized", status_code=401)


class Target(BaseModel):
    transport: StreamTransport
    adb_target: str
    physical_id: str


router = APIRouter(prefix="/internal/v1/stream-targets", dependencies=[Depends(trusted)])


@router.post("/{device_id}", response_model=Target)
async def resolve_target(device_id: str, container: Container = Depends(get_container)) -> Target:
    device = await container.devices.get(device_id)
    target = await container.reachability.resolve(device)
    return Target(transport=target.transport, adb_target=target.adb_target, physical_id=target.physical_id)

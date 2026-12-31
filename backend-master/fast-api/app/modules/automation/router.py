from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization.dependencies import require_permission
from app.core.authorization.types import PERMISSION_DEFINITION_ATTR
from app.database.session import get_db_session
from app.integrations.automation.client import (
    AutomationServiceClient,
    get_automation_client,
)
from app.integrations.stream.client import (
    StreamServiceClient, StreamStatus, get_stream_client, optional_stream_status,
)
from app.modules.automation.definitions import (
    AUTO_DEVICE_CONTROL,
    AUTO_DEVICE_VIEW,
)
from app.modules.automation.schemas import (
    AutomationDevice,
    AutomationDeviceListResponse,
    AutomationStreamCreate,
    AutomationStreamSession,
)
from app.modules.identity.dependencies import AuthContext
from app.modules.infrastructure.models import jobs
from app.modules.infrastructure.admission import reserve, no_jobs
from app.core.exceptions import AppException
from app.modules.rbac import service as rbac_service
from app.shared.schemas import ErrorResponse, MessageResponse

router = APIRouter(prefix="/automation", tags=["Automation"])


async def get_device_stream_control_access(
    auth_context: Annotated[AuthContext, Depends(require_permission(AUTO_DEVICE_VIEW))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> bool:
    if auth_context.user.is_system_admin:
        return True
    return await rbac_service.user_has_permission(
        db_session,
        user_id=auth_context.user_id,
        permission_code=AUTO_DEVICE_CONTROL.code,
    )


setattr(
    get_device_stream_control_access, PERMISSION_DEFINITION_ATTR, AUTO_DEVICE_CONTROL
)


def overlay_stream(device: AutomationDevice, state: StreamStatus | None) -> AutomationDevice:
    device.stream_available = bool(state and state.ready and device.stream_available)
    device.capabilities["screen_stream"] = device.stream_available
    device.stream_state = state.states.get(device.device_id, "idle") if state else "unavailable"
    return device


@router.get(
    "/devices",
    response_model=AutomationDeviceListResponse,
    operation_id="listAutomationDevices",
    dependencies=[Depends(require_permission(AUTO_DEVICE_VIEW))],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def list_automation_devices(
    client: Annotated[AutomationServiceClient, Depends(get_automation_client)],
) -> AutomationDeviceListResponse:
    payload = await client.get("/api/v1/devices")
    state = await optional_stream_status()
    # Automation supplies transport eligibility only; Core adds Stream-owned state.
    for item in payload.get("items", []):
        item["stream_state"] = "unavailable"
    devices = AutomationDeviceListResponse.model_validate(payload)
    for device in devices.items:
        overlay_stream(device, state)
    return devices


@router.get(
    "/devices/{device_id}",
    response_model=AutomationDevice,
    operation_id="getAutomationDevice",
    dependencies=[Depends(require_permission(AUTO_DEVICE_VIEW))],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def get_automation_device(
    device_id: str,
    client: Annotated[AutomationServiceClient, Depends(get_automation_client)],
) -> AutomationDevice:
    payload = await client.get(f"/api/v1/devices/{device_id}")
    device = AutomationDevice.model_validate(dict(payload, stream_state="unavailable"))
    return overlay_stream(device, await optional_stream_status())


@router.post(
    "/devices/{device_id}/restart",
    response_model=MessageResponse,
    operation_id="restartAutomationDevice",
    dependencies=[Depends(require_permission(AUTO_DEVICE_CONTROL))],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def restart_automation_device(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    device_id: str,
    client: Annotated[AutomationServiceClient, Depends(get_automation_client)],
) -> MessageResponse:
    if await db.scalar(
        select(jobs.c.id).where(jobs.c.active, jobs.c.device_id == device_id)
    ):
        raise HTTPException(409, "Deployment in progress")
    response = await client.post(f"/api/v1/devices/{device_id}/restart", {})
    return MessageResponse.model_validate(response)


@router.post(
    "/devices/{device_id}/screenshot",
    response_class=Response,
    operation_id="captureAutomationDeviceScreenshot",
    dependencies=[Depends(require_permission(AUTO_DEVICE_VIEW))],
    responses={
        200: {"content": {"image/png": {}}, "description": "Device screenshot"},
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
    },
)
async def capture_automation_device_screenshot(
    device_id: str,
    client: Annotated[AutomationServiceClient, Depends(get_automation_client)],
) -> Response:
    downstream = await client.post_binary(f"/api/v1/devices/{device_id}/screenshot")
    headers: dict[str, str] = {}
    content_disposition = downstream.headers.get("content-disposition")
    if content_disposition:
        headers["Content-Disposition"] = content_disposition
    return Response(
        content=downstream.content,
        media_type=downstream.headers.get("content-type", "image/png"),
        headers=headers,
    )


@router.post(
    "/devices/{device_id}/streams",
    response_model=AutomationStreamSession,
    status_code=status.HTTP_201_CREATED,
    operation_id="createAutomationDeviceStream",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def create_automation_device_stream(
    device_id: str,
    payload: AutomationStreamCreate,
    can_control: Annotated[bool, Depends(get_device_stream_control_access)],
    client: Annotated[StreamServiceClient, Depends(get_stream_client)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AutomationStreamSession:
    async with reserve(db, device_id, operation="stream") as admission:
        await no_jobs(db, device_id)
        await db.commit()
        # Preflight cannot create a capture. Do not retain a reservation merely
        # because an optional Stream service is disabled or unavailable.
        await client.status()
        admission.uncertain = True
        try:
            response = await client.post(
                f"/api/v1/devices/{device_id}/streams",
                {"profile": payload.profile, "allow_control": can_control},
            )
        except AppException as exc:
            # A received 4xx rejection has a known outcome. A transport failure,
            # malformed response, cancellation or 5xx is deliberately uncertain.
            if 400 <= exc.status_code < 500:
                admission.uncertain = False
            raise
        result = AutomationStreamSession.model_validate(response)
        admission.uncertain = False
        return result


@router.get(
    "/devices/{device_id}/streams/{session_id}",
    response_model=AutomationStreamSession,
    operation_id="getAutomationDeviceStream",
    dependencies=[Depends(require_permission(AUTO_DEVICE_VIEW))],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def get_automation_device_stream(
    device_id: str,
    session_id: str,
    can_control: Annotated[bool, Depends(get_device_stream_control_access)],
    client: Annotated[StreamServiceClient, Depends(get_stream_client)],
) -> AutomationStreamSession:
    response = await client.get(f"/api/v1/devices/{device_id}/streams/{session_id}", allow_control=can_control)
    return AutomationStreamSession.model_validate(response)


@router.delete(
    "/devices/{device_id}/streams/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="deleteAutomationDeviceStream",
    dependencies=[Depends(require_permission(AUTO_DEVICE_VIEW))],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def delete_automation_device_stream(
    device_id: str,
    session_id: str,
    client: Annotated[StreamServiceClient, Depends(get_stream_client)],
) -> Response:
    await client.delete(f"/api/v1/devices/{device_id}/streams/{session_id}")
    return Response(status_code=status.HTTP_204_NO_CONTENT)

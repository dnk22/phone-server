import secrets

from fastapi import APIRouter, Depends, Request, Response, status

from app.api.schemas import CreateStreamRequest, StreamSessionResponse
from app.core.config import get_settings
from app.core.errors import ServiceError
from app.dependencies import Container, get_container


def trusted(request: Request) -> None:
    key = get_settings().STREAM_SERVICE_TOKEN
    if (
        not request.client or request.client.host not in ("127.0.0.1", "::1")
        or not secrets.compare_digest(request.headers.get("authorization", "").encode(), b"Bearer " + key.encode())
    ):
        raise ServiceError("STREAM_UNAUTHORIZED", "Unauthorized", status_code=401)


router = APIRouter(dependencies=[Depends(trusted)])
prefix = "/api/v1/devices/{device_id}/streams"


@router.get("/internal/v1/status")
async def stream_status(container: Container = Depends(get_container)) -> dict:
    return await container.streams.status()


@router.post(prefix, response_model=StreamSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_stream(device_id: str, payload: CreateStreamRequest, container: Container = Depends(get_container)) -> StreamSessionResponse:
    profile = payload.profile or get_settings().SCREEN_STREAM_DEFAULT_PROFILE
    return StreamSessionResponse.from_domain(
        await container.streams.create(device_id, profile, allow_control=payload.allow_control)
    )


@router.get(prefix + "/{session_id}", response_model=StreamSessionResponse)
async def get_stream(device_id: str, session_id: str, allow_control: bool = False, container: Container = Depends(get_container)) -> StreamSessionResponse:
    return StreamSessionResponse.from_domain(
        await container.streams.get(device_id, session_id, allow_control=allow_control)
    )


@router.delete(prefix + "/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_stream(device_id: str, session_id: str, container: Container = Depends(get_container)) -> Response:
    await container.streams.destroy(device_id, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

from fastapi import APIRouter, Depends, Response, status

from app.api.schemas import CreateStreamRequest, StreamSessionResponse
from app.core.config import get_settings
from app.dependencies import Container, get_container

router = APIRouter(prefix="/api/v1/devices/{device_id}/streams")


@router.post("", response_model=StreamSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_stream(
    device_id: str,
    payload: CreateStreamRequest,
    container: Container = Depends(get_container),
) -> StreamSessionResponse:
    profile = payload.profile or get_settings().SCREEN_STREAM_DEFAULT_PROFILE
    return StreamSessionResponse.from_domain(
        await container.streams.create(device_id, profile, allow_control=payload.allow_control)
    )


@router.get("/{session_id}", response_model=StreamSessionResponse)
async def get_stream(
    device_id: str,
    session_id: str,
    container: Container = Depends(get_container),
) -> StreamSessionResponse:
    return StreamSessionResponse.from_domain(await container.streams.get(device_id, session_id))


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_stream(
    device_id: str,
    session_id: str,
    container: Container = Depends(get_container),
) -> Response:
    await container.streams.destroy(device_id, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

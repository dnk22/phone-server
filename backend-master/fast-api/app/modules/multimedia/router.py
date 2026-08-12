from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import TypeAdapter

from app.core.authorization.dependencies import require_permission
from app.integrations.multimedia.client import MultimediaServiceClient, get_multimedia_client
from app.modules.multimedia.definitions import (
    MEDIA_WORKFLOW_LIST,
    VIDEO_DOWNLOAD_EXECUTE,
    VIDEO_DOWNLOAD_INFO,
)
from app.modules.multimedia.schemas import (
    CreateVideoDownloadRequest,
    CreateVideoDownloadResponse,
    DownloadJobResponse,
    InspectVideoRequest,
    InspectVideoResponse,
    MultimediaWorkflowListResponse,
)
from app.shared.schemas import ErrorResponse

router = APIRouter(prefix="/multimedia", tags=["Multimedia"])
create_download_response_adapter = TypeAdapter(CreateVideoDownloadResponse)


@router.get(
    "/workflows",
    response_model=MultimediaWorkflowListResponse,
    operation_id="listMultimediaWorkflows",
    dependencies=[Depends(require_permission(MEDIA_WORKFLOW_LIST))],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def list_multimedia_workflows() -> MultimediaWorkflowListResponse:
    return MultimediaWorkflowListResponse(items=[])


@router.post(
    "/video-downloads/inspect",
    response_model=InspectVideoResponse,
    operation_id="inspectVideoDownload",
    dependencies=[Depends(require_permission(VIDEO_DOWNLOAD_INFO))],
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def inspect_video_download(
    payload: InspectVideoRequest,
    client: Annotated[MultimediaServiceClient, Depends(get_multimedia_client)],
) -> InspectVideoResponse:
    response = await client.post("/video-downloads/inspect", payload.model_dump())
    return InspectVideoResponse.model_validate(response)


@router.post(
    "/video-downloads",
    response_model=CreateVideoDownloadResponse,
    operation_id="createVideoDownload",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_permission(VIDEO_DOWNLOAD_EXECUTE))],
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def create_video_download(
    payload: CreateVideoDownloadRequest,
    client: Annotated[MultimediaServiceClient, Depends(get_multimedia_client)],
) -> CreateVideoDownloadResponse:
    response = await client.post("/video-downloads", payload.model_dump())
    return create_download_response_adapter.validate_python(response)


@router.get(
    "/video-downloads/{job_id}",
    response_model=DownloadJobResponse,
    operation_id="getVideoDownload",
    dependencies=[Depends(require_permission(VIDEO_DOWNLOAD_EXECUTE))],
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def get_video_download(
    job_id: str,
    client: Annotated[MultimediaServiceClient, Depends(get_multimedia_client)],
) -> DownloadJobResponse:
    response = await client.get(f"/video-downloads/{job_id}")
    return DownloadJobResponse.model_validate(response)


@router.post(
    "/video-downloads/{job_id}/cancel",
    response_model=DownloadJobResponse,
    operation_id="cancelVideoDownload",
    dependencies=[Depends(require_permission(VIDEO_DOWNLOAD_EXECUTE))],
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def cancel_video_download(
    job_id: str,
    client: Annotated[MultimediaServiceClient, Depends(get_multimedia_client)],
) -> DownloadJobResponse:
    response = await client.post(f"/video-downloads/{job_id}/cancel")
    return DownloadJobResponse.model_validate(response)

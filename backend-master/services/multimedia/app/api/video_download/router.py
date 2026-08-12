from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, status
from fastapi.responses import FileResponse

from app.api.video_download.schemas import (
    CreateDownloadRequest,
    DirectDownloadResponse,
    DownloadJobResponse,
    InspectVideoRequest,
    InspectVideoResponse,
    ProcessingDownloadResponse,
)
from app.application.video_download.cancel_download import CancelDownload
from app.application.video_download.create_download import CreateDownload
from app.application.video_download.get_download import GetDownload
from app.application.video_download.inspect_video import InspectVideo
from app.core.errors import ServiceError
from app.dependencies import Container, get_container
from app.domain.video_download.models import DirectDownload
from app.integrations.stream_ticket import StreamTicketService

router = APIRouter()


def inspector(container: Container = Depends(get_container)) -> InspectVideo:
    return container.inspector


def creator(container: Container = Depends(get_container)) -> CreateDownload:
    return container.creator


def getter(container: Container = Depends(get_container)) -> GetDownload:
    return container.getter


def canceller(container: Container = Depends(get_container)) -> CancelDownload:
    return container.canceller


def tickets(container: Container = Depends(get_container)) -> StreamTicketService:
    return container.tickets


@router.post("/video-downloads/inspect", response_model=InspectVideoResponse)
async def inspect_video(
    payload: InspectVideoRequest,
    use_case: InspectVideo = Depends(inspector),
) -> InspectVideoResponse:
    inspected = await use_case.execute(payload.url)
    return InspectVideoResponse.from_domain(inspected)


@router.post(
    "/video-downloads",
    response_model=DirectDownloadResponse | ProcessingDownloadResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_download(
    payload: CreateDownloadRequest,
    use_case: CreateDownload = Depends(creator),
) -> DirectDownloadResponse | ProcessingDownloadResponse:
    result = await use_case.execute(url=payload.url, format_id=payload.format_id)
    if isinstance(result, DirectDownload):
        return DirectDownloadResponse(download_url=result.download_url, expires_at=result.expires_at)
    return ProcessingDownloadResponse(job_id=result.job_id)


@router.get("/video-downloads/{job_id}", response_model=DownloadJobResponse)
async def get_download(job_id: str, use_case: GetDownload = Depends(getter)) -> DownloadJobResponse:
    return DownloadJobResponse.from_domain(use_case.execute(job_id))


@router.post("/video-downloads/{job_id}/cancel", response_model=DownloadJobResponse)
async def cancel_download(job_id: str, use_case: CancelDownload = Depends(canceller)) -> DownloadJobResponse:
    return DownloadJobResponse.from_domain(use_case.execute(job_id))


@router.api_route("/files/{token}", methods=["GET", "HEAD"], include_in_schema=False)
async def download_processed_file(
    token: str,
    ticket_service: StreamTicketService = Depends(tickets),
) -> FileResponse:
    payload = ticket_service.read_processed(token)
    path = Path(str(payload.get("path", ""))).resolve()
    if not path.is_file():
        raise ServiceError("JOB_NOT_FOUND", "File download không còn tồn tại.", status_code=404)
    return FileResponse(path, filename=str(payload.get("filename") or path.name))

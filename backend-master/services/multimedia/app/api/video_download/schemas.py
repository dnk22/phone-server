from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.video_download.models import (
    BackendDownloadTarget,
    DirectDownloadTarget,
    DownloadJob,
    DownloadTarget,
    InspectedVideo,
)


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


def validate_url(value: str) -> str:
    normalized = value.strip()
    try:
        parsed = urlsplit(normalized)
    except ValueError as exc:
        raise ValueError("URL không hợp lệ.") from exc
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        raise ValueError("URL phải là địa chỉ HTTP hoặc HTTPS tuyệt đối.")
    return normalized


class InspectVideoRequest(APIModel):
    url: str

    _validate_url = field_validator("url")(validate_url)


class CreateDownloadRequest(APIModel):
    url: str
    format_id: str = Field(min_length=1, max_length=256)

    _validate_url = field_validator("url")(validate_url)

    @field_validator("format_id")
    @classmethod
    def trim_format_id(cls, value: str) -> str:
        return value.strip()


class DirectDownloadTargetResponse(APIModel):
    strategy: Literal["direct"] = "direct"
    url: str
    expires_at: datetime | None = None


class BackendDownloadTargetResponse(APIModel):
    strategy: Literal["backend"] = "backend"


DownloadTargetResponse = Annotated[
    DirectDownloadTargetResponse | BackendDownloadTargetResponse,
    Field(discriminator="strategy"),
]


def download_target_response(value: DownloadTarget) -> DownloadTargetResponse:
    if isinstance(value, DirectDownloadTarget):
        return DirectDownloadTargetResponse(
            url=value.url,
            expires_at=value.expires_at,
        )
    if isinstance(value, BackendDownloadTarget):
        return BackendDownloadTargetResponse()
    raise TypeError(f"Unsupported download target: {type(value).__name__}")


class VideoFormatResponse(APIModel):
    format_id: str
    resolution: str
    label: str
    ext: str
    vcodec: str
    acodec: str
    size_bytes: int | None
    size_text: str | None
    download: DownloadTargetResponse


class AudioFormatResponse(APIModel):
    format_id: str
    ext: str
    quality: str
    size_bytes: int | None
    size_text: str | None
    download: DownloadTargetResponse


class InspectVideoResponse(APIModel):
    title: str
    thumbnail_url: str | None
    preview_url: str | None
    duration_seconds: int | None
    uploader: str | None
    description: str | None
    videos: list[VideoFormatResponse]
    audios: list[AudioFormatResponse]
    source: str

    @classmethod
    def from_domain(cls, value: InspectedVideo) -> InspectVideoResponse:
        return cls(
            title=value.title,
            thumbnail_url=value.thumbnail_url,
            preview_url=value.preview_url,
            duration_seconds=value.duration_seconds,
            uploader=value.uploader,
            description=value.description,
            videos=[
                VideoFormatResponse(
                    format_id=item.format_id,
                    resolution=item.resolution,
                    label=item.label,
                    ext=item.ext,
                    vcodec=item.vcodec,
                    acodec=item.acodec,
                    size_bytes=item.size_bytes,
                    size_text=item.size_text,
                    download=download_target_response(item.download),
                )
                for item in value.videos
            ],
            audios=[
                AudioFormatResponse(
                    format_id=item.format_id,
                    ext=item.ext,
                    quality=item.quality,
                    size_bytes=item.size_bytes,
                    size_text=item.size_text,
                    download=download_target_response(item.download),
                )
                for item in value.audios
            ],
            source=value.source,
        )


class ProcessingDownloadResponse(APIModel):
    job_id: str
    status: Literal["queued"] = "queued"


class DownloadJobResponse(APIModel):
    job_id: str
    status: Literal["queued", "running", "post_processing", "completed", "failed", "cancelled"]
    progress: float
    downloaded_bytes: int
    total_bytes: int
    speed: float | None
    eta: int | None
    error_message: str | None
    download_url: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, value: DownloadJob) -> DownloadJobResponse:
        return cls(
            job_id=value.job_id,
            status=value.status,
            progress=round(value.progress, 2),
            downloaded_bytes=value.downloaded_bytes,
            total_bytes=value.total_bytes,
            speed=value.speed,
            eta=value.eta,
            error_message=value.error_message,
            download_url=value.download_url,
            created_at=value.created_at,
            updated_at=value.updated_at,
        )

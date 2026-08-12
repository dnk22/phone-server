from __future__ import annotations

from datetime import datetime
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.video_download.models import DownloadJob, InspectedVideo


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


class VideoFormatResponse(APIModel):
    format_id: str
    resolution: str
    label: str
    is_render: bool
    delivery_mode: Literal["direct", "processing"]
    direct_link: str = ""
    size_bytes: int
    size_text: str
    vcodec: str
    ext: str


class AudioFormatResponse(APIModel):
    format_id: str
    ext: str
    quality: str
    is_render: bool = True
    delivery_mode: Literal["processing"] = "processing"
    direct_link: str = ""
    size_bytes: int = 0
    size_text: str = ""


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
    is_tiktok: bool
    affiliate_link: str | None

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
                    is_render=item.is_render,
                    delivery_mode=item.delivery_mode,
                    size_bytes=item.size_bytes,
                    size_text=item.size_text,
                    vcodec=item.vcodec,
                    ext=item.ext,
                )
                for item in value.videos
            ],
            audios=[
                AudioFormatResponse(format_id=item.format_id, ext=item.ext, quality=item.quality)
                for item in value.audios
            ],
            source=value.source,
            is_tiktok=value.is_tiktok,
            affiliate_link=value.affiliate_link,
        )


class DirectDownloadResponse(APIModel):
    delivery_mode: Literal["direct"] = "direct"
    download_url: str
    expires_at: datetime


class ProcessingDownloadResponse(APIModel):
    delivery_mode: Literal["processing"] = "processing"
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

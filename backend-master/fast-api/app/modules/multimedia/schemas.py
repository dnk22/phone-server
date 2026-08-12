from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator

from app.shared.schemas import APIModel


class MultimediaWorkflowSummary(APIModel):
    name: str
    type: str
    version: str
    status: str
    updated_at: datetime


class MultimediaWorkflowListResponse(APIModel):
    items: list[MultimediaWorkflowSummary]


def validate_media_url(value: str) -> str:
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

    _validate_url = field_validator("url")(validate_media_url)


class CreateVideoDownloadRequest(APIModel):
    url: str
    format_id: str = Field(min_length=1, max_length=256)

    _validate_url = field_validator("url")(validate_media_url)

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
    direct_link: str
    size_bytes: int
    size_text: str
    vcodec: str
    ext: str


class AudioFormatResponse(APIModel):
    format_id: str
    ext: str
    quality: str
    is_render: bool
    delivery_mode: Literal["direct", "processing"]
    direct_link: str
    size_bytes: int
    size_text: str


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


class DirectDownloadResponse(APIModel):
    delivery_mode: Literal["direct"]
    download_url: str
    expires_at: datetime


class ProcessingDownloadResponse(APIModel):
    delivery_mode: Literal["processing"]
    job_id: str
    status: Literal["queued"]


CreateVideoDownloadResponse = Annotated[
    DirectDownloadResponse | ProcessingDownloadResponse,
    Field(discriminator="delivery_mode"),
]


class DownloadJobResponse(APIModel):
    job_id: str
    status: Literal[
        "queued",
        "running",
        "post_processing",
        "completed",
        "failed",
        "cancelled",
    ]
    progress: float
    downloaded_bytes: int
    total_bytes: int
    speed: float | None
    eta: int | None
    error_message: str | None
    download_url: str | None
    created_at: datetime
    updated_at: datetime

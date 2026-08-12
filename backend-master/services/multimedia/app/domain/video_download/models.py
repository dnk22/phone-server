from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from typing import Any

from app.domain.video_download.enums import DeliveryMode, JobStatus


@dataclass(frozen=True, slots=True)
class UpstreamRequestHeaders:
    user_agent: str | None = None
    referer: str | None = None
    origin: str | None = None


@dataclass(frozen=True, slots=True)
class VideoFormat:
    format_id: str
    resolution: str
    label: str
    is_render: bool
    delivery_mode: DeliveryMode
    size_bytes: int
    size_text: str
    vcodec: str
    ext: str
    upstream_url: str
    content_type: str
    upstream_headers: UpstreamRequestHeaders | None = None


@dataclass(frozen=True, slots=True)
class AudioFormat:
    format_id: str
    ext: str
    quality: str
    is_render: bool = True
    delivery_mode: DeliveryMode = DeliveryMode.PROCESSING


@dataclass(frozen=True, slots=True)
class InspectedVideo:
    title: str
    thumbnail_url: str | None
    preview_url: str | None
    duration_seconds: int | None
    uploader: str | None
    description: str | None
    videos: tuple[VideoFormat, ...]
    audios: tuple[AudioFormat, ...]
    source: str
    is_tiktok: bool
    affiliate_link: str | None
    raw_info: dict[str, Any] = field(repr=False)

    def find_format(self, format_id: str) -> VideoFormat | AudioFormat | None:
        return next(
            (item for item in (*self.videos, *self.audios) if item.format_id == format_id),
            None,
        )


@dataclass(frozen=True, slots=True)
class DirectDownload:
    download_url: str
    expires_at: datetime


@dataclass(slots=True)
class DownloadJob:
    job_id: str
    url: str
    format_id: str
    title: str
    status: JobStatus = JobStatus.QUEUED
    progress: float = 0.0
    downloaded_bytes: int = 0
    total_bytes: int = 0
    speed: float | None = None
    eta: int | None = None
    error_message: str | None = None
    download_url: str | None = None
    output_path: Path | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    cancellation: Event = field(default_factory=Event, repr=False)

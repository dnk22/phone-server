from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from typing import Any

from app.domain.video_download.enums import DownloadStrategy, JobStatus


@dataclass(frozen=True, slots=True)
class DirectDownloadTarget:
    url: str
    expires_at: datetime | None = None
    strategy: DownloadStrategy = field(
        default=DownloadStrategy.DIRECT,
        init=False,
    )


@dataclass(frozen=True, slots=True)
class BackendDownloadTarget:
    strategy: DownloadStrategy = field(
        default=DownloadStrategy.BACKEND,
        init=False,
    )


DownloadTarget = DirectDownloadTarget | BackendDownloadTarget


@dataclass(frozen=True, slots=True)
class VideoFormat:
    format_id: str
    resolution: str
    label: str
    size_bytes: int | None
    size_text: str | None
    vcodec: str
    acodec: str
    ext: str
    download: DownloadTarget


@dataclass(frozen=True, slots=True)
class AudioFormat:
    format_id: str
    ext: str
    quality: str
    size_bytes: int | None
    size_text: str | None
    download: DownloadTarget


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
    raw_info: dict[str, Any] = field(repr=False)

    def find_format(self, format_id: str) -> VideoFormat | AudioFormat | None:
        return next(
            (item for item in (*self.videos, *self.audios) if item.format_id == format_id),
            None,
        )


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

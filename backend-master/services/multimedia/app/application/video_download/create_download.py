from __future__ import annotations

import re

from app.core.errors import ServiceError
from app.domain.video_download.enums import DeliveryMode
from app.domain.video_download.models import AudioFormat, DirectDownload, DownloadJob, VideoFormat
from app.integrations.ffmpeg import FfmpegClient
from app.integrations.stream_ticket import StreamTicketService
from app.application.video_download.inspect_video import InspectVideo
from app.application.video_download.jobs import JobManager


class CreateDownload:
    def __init__(
        self,
        *,
        inspector: InspectVideo,
        jobs: JobManager,
        ffmpeg: FfmpegClient,
        tickets: StreamTicketService,
    ) -> None:
        self._inspector = inspector
        self._jobs = jobs
        self._ffmpeg = ffmpeg
        self._tickets = tickets

    async def execute(self, *, url: str, format_id: str) -> DirectDownload | DownloadJob:
        inspected = await self._inspector.execute(url)
        selected = inspected.find_format(format_id)
        if selected is None:
            raise ServiceError("FORMAT_NOT_AVAILABLE", "Định dạng đã chọn không còn khả dụng.", status_code=404)
        if isinstance(selected, VideoFormat) and selected.delivery_mode == DeliveryMode.DIRECT:
            filename = _filename(inspected.title, selected.ext.lower())
            download_url, expires_at = self._tickets.issue_upstream(
                upstream_url=selected.upstream_url,
                filename=filename,
                content_type=selected.content_type,
                headers=selected.upstream_headers,
            )
            return DirectDownload(download_url=download_url, expires_at=expires_at)

        if isinstance(selected, (VideoFormat, AudioFormat)):
            self._ffmpeg.require_available()
        job = self._jobs.create(url=url, format_id=format_id, title=inspected.title)
        return job


def _filename(title: str, extension: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._ -]+", "_", title).strip(" ._")[:100] or "video"
    return f"{stem}.{extension}"

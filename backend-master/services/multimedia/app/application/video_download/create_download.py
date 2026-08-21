from __future__ import annotations

from app.application.video_download.inspect_video import InspectVideo
from app.application.video_download.jobs import JobManager
from app.core.errors import ServiceError
from app.domain.video_download.enums import DownloadStrategy
from app.domain.video_download.models import AudioFormat, DownloadJob, VideoFormat
from app.integrations.ffmpeg import FfmpegClient


class CreateDownload:
    def __init__(
        self,
        *,
        inspector: InspectVideo,
        jobs: JobManager,
        ffmpeg: FfmpegClient,
    ) -> None:
        self._inspector = inspector
        self._jobs = jobs
        self._ffmpeg = ffmpeg

    async def execute(self, *, url: str, format_id: str) -> DownloadJob:
        inspected = await self._inspector.execute(url)
        selected = inspected.find_format(format_id)
        if selected is None:
            raise ServiceError(
                "VIDEO_FORMAT_UNAVAILABLE",
                "Định dạng đã chọn không còn khả dụng.",
                status_code=404,
            )
        if (
            isinstance(selected, VideoFormat)
            and selected.download.strategy == DownloadStrategy.DIRECT
        ):
            raise ServiceError(
                "VIDEO_FORMAT_UNAVAILABLE",
                "Định dạng direct phải được tải từ URL trong kết quả inspect mới nhất.",
                status_code=409,
            )

        if isinstance(selected, (VideoFormat, AudioFormat)):
            self._ffmpeg.require_available()
        job = self._jobs.create(url=url, format_id=format_id, title=inspected.title)
        return job

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

from app.application.video_download.cancel_download import CancelDownload
from app.application.video_download.create_download import CreateDownload
from app.application.video_download.get_download import GetDownload
from app.application.video_download.inspect_video import InspectVideo
from app.application.video_download.jobs import JobManager
from app.core.config import get_settings
from app.integrations.ffmpeg import FfmpegClient
from app.integrations.stream_ticket import StreamTicketService
from app.integrations.yt_dlp import YtDlpClient


class Container:
    def __init__(self) -> None:
        settings = get_settings()
        executor = ThreadPoolExecutor(
            max_workers=settings.MULTIMEDIA_DOWNLOAD_WORKERS,
            thread_name_prefix="multimedia-download",
        )
        yt_dlp = YtDlpClient(settings.MULTIMEDIA_AFFILIATE_LINK)
        tickets = StreamTicketService(
            secret=settings.STREAM_TICKET_SECRET,
            stream_base_url=settings.STREAM_BASE_URL,
            public_base_url=settings.MULTIMEDIA_PUBLIC_BASE_URL,
            ttl_seconds=settings.STREAM_TICKET_TTL_SECONDS,
        )
        jobs = JobManager(
            executor=executor,
            yt_dlp=yt_dlp,
            tickets=tickets,
            temp_root=settings.MULTIMEDIA_DOWNLOAD_TEMP_DIR,
            completed_root=settings.MULTIMEDIA_DOWNLOAD_COMPLETED_DIR,
        )
        jobs.ensure_storage()
        inspector = InspectVideo(yt_dlp, executor)

        self.inspector = inspector
        self.creator = CreateDownload(
            inspector=inspector,
            jobs=jobs,
            ffmpeg=FfmpegClient(),
            tickets=tickets,
        )
        self.getter = GetDownload(jobs, tickets)
        self.canceller = CancelDownload(jobs)
        self.jobs = jobs
        self.tickets = tickets
        self.ffmpeg = FfmpegClient()

    def close(self) -> None:
        self.jobs.close()


@lru_cache
def get_container() -> Container:
    return Container()


def close_container() -> None:
    if get_container.cache_info().currsize:
        get_container().close()
        get_container.cache_clear()

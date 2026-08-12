from app.application.video_download.jobs import JobManager
from app.domain.video_download.models import DownloadJob


class CancelDownload:
    def __init__(self, jobs: JobManager) -> None:
        self._jobs = jobs

    def execute(self, job_id: str) -> DownloadJob:
        return self._jobs.cancel(job_id)

from app.application.video_download.jobs import JobManager
from app.domain.video_download.enums import JobStatus
from app.domain.video_download.models import DownloadJob
from app.integrations.stream_ticket import StreamTicketService


class GetDownload:
    def __init__(self, jobs: JobManager, tickets: StreamTicketService) -> None:
        self._jobs = jobs
        self._tickets = tickets

    def execute(self, job_id: str) -> DownloadJob:
        job = self._jobs.get(job_id)
        if job.status == JobStatus.COMPLETED and job.output_path is not None:
            job.download_url = self._tickets.issue_processed(
                job_id=job.job_id,
                path=job.output_path,
                filename=job.output_path.name,
            )
        return job

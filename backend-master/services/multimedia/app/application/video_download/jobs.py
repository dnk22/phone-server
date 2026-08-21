from __future__ import annotations

import logging
import shutil
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.core.errors import ServiceError
from app.domain.video_download.enums import JobStatus
from app.domain.video_download.errors import DownloadCancelled, job_not_found
from app.domain.video_download.models import AudioFormat, DownloadJob, VideoFormat
from app.integrations.download_ticket import DownloadTicketService
from app.integrations.yt_dlp import YtDlpClient
from app.integrations.yt_dlp.progress import create_progress_hook

logger = logging.getLogger(__name__)


class JobManager:
    def __init__(
        self,
        *,
        executor: ThreadPoolExecutor,
        yt_dlp: YtDlpClient,
        tickets: DownloadTicketService,
        temp_root: Path,
        completed_root: Path,
    ) -> None:
        self.executor = executor
        self._yt_dlp = yt_dlp
        self._tickets = tickets
        self._temp_root = temp_root.resolve()
        self._completed_root = completed_root.resolve()
        self._jobs: dict[str, DownloadJob] = {}
        self._futures: dict[str, Future[None]] = {}
        self._lock = threading.RLock()

    def ensure_storage(self) -> None:
        self._temp_root.mkdir(parents=True, exist_ok=True)
        self._completed_root.mkdir(parents=True, exist_ok=True)

    def create(self, *, url: str, format_id: str, title: str) -> DownloadJob:
        job = DownloadJob(job_id=str(uuid4()), url=url, format_id=format_id, title=title)
        with self._lock:
            self._jobs[job.job_id] = job
            self._futures[job.job_id] = self.executor.submit(self._run, job.job_id)
        return job

    def get(self, job_id: str) -> DownloadJob:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise job_not_found()
            return job

    def cancel(self, job_id: str) -> DownloadJob:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise job_not_found()
            if job.status in {JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED}:
                raise ServiceError("JOB_CANCELLED", "Download job đã kết thúc và không thể hủy.", status_code=409)
            job.cancellation.set()
            future = self._futures.get(job_id)
            if job.status == JobStatus.QUEUED and future is not None and future.cancel():
                self._set(job, status=JobStatus.CANCELLED, error_message="Download đã được hủy.")
            return job

    def close(self) -> None:
        with self._lock:
            for job in self._jobs.values():
                if job.status in {JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.POST_PROCESSING}:
                    job.cancellation.set()
        self.executor.shutdown(wait=False, cancel_futures=True)

    def _run(self, job_id: str) -> None:
        job = self.get(job_id)
        temp_dir = self._temp_root / job.job_id
        completed_dir = self._completed_root / job.job_id
        try:
            if job.cancellation.is_set():
                raise DownloadCancelled
            temp_dir.mkdir(parents=True, exist_ok=False)
            self._set(job, status=JobStatus.RUNNING)
            inspected = self._yt_dlp.inspect(job.url)
            selected = inspected.find_format(job.format_id)
            if selected is None:
                raise ServiceError(
                    "VIDEO_FORMAT_UNAVAILABLE",
                    "Định dạng đã chọn không còn khả dụng.",
                    status_code=404,
                )
            logger.info(
                "Starting backend video download job.",
                extra={
                    "provider": inspected.source,
                    "format_id": selected.format_id,
                    "job_id": job.job_id,
                    "strategy": "backend",
                },
            )

            audio_extension = None
            if isinstance(selected, AudioFormat):
                audio_extension = selected.ext.lower()
                selector = "bestaudio/best"
            elif isinstance(selected, VideoFormat) and selected.acodec == "NONE":
                selector = f"{selected.format_id}+bestaudio/{selected.format_id}"
            else:
                selector = selected.format_id

            hook = create_progress_hook(
                is_cancelled=job.cancellation.is_set,
                update=lambda **values: self._update_progress(job, **values),
            )
            self._yt_dlp.download(
                url=job.url,
                format_selector=selector,
                output_dir=temp_dir,
                progress_hook=hook,
                audio_extension=audio_extension,
            )
            if job.cancellation.is_set():
                raise DownloadCancelled
            self._set(job, status=JobStatus.POST_PROCESSING)
            output = self._find_output(temp_dir)
            completed_dir.mkdir(parents=True, exist_ok=False)
            final_path = completed_dir / output.name
            shutil.move(str(output), final_path)
            download_url = self._tickets.issue_processed(
                job_id=job.job_id,
                path=final_path,
                filename=final_path.name,
            )
            self._set(
                job,
                status=JobStatus.COMPLETED,
                progress=100.0,
                output_path=final_path,
                download_url=download_url,
                eta=None,
                speed=None,
            )
        except DownloadCancelled:
            self._set(job, status=JobStatus.CANCELLED, error_message="Download đã được hủy.")
        except ServiceError as exc:
            if job.cancellation.is_set():
                self._set(job, status=JobStatus.CANCELLED, error_message="Download đã được hủy.")
            else:
                self._set(job, status=JobStatus.FAILED, error_message=exc.message)
        except Exception:
            logger.exception("Unexpected processing job failure.", extra={"job_id": job.job_id})
            self._set(job, status=JobStatus.FAILED, error_message="Không thể hoàn tất download.")
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    def _update_progress(self, job: DownloadJob, **values: object) -> None:
        post_processing = bool(values.pop("post_processing", False))
        if post_processing:
            values["status"] = JobStatus.POST_PROCESSING
        self._set(job, **values)

    def _set(self, job: DownloadJob, **values: object) -> None:
        with self._lock:
            for key, value in values.items():
                setattr(job, key, value)
            job.updated_at = datetime.now(UTC)

    @staticmethod
    def _find_output(directory: Path) -> Path:
        outputs = [
            path
            for path in directory.iterdir()
            if path.is_file() and path.suffix not in {".part", ".ytdl"}
        ]
        if not outputs:
            raise ServiceError(
                "VIDEO_PROCESSING_FAILED",
                "Không tìm thấy file sau khi xử lý.",
            )
        return max(outputs, key=lambda path: path.stat().st_size)

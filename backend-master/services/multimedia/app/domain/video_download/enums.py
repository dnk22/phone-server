from enum import StrEnum


class DownloadStrategy(StrEnum):
    DIRECT = "direct"
    BACKEND = "backend"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    POST_PROCESSING = "post_processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

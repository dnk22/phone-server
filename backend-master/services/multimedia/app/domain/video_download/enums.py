from enum import StrEnum


class DeliveryMode(StrEnum):
    DIRECT = "direct"
    PROCESSING = "processing"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    POST_PROCESSING = "post_processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

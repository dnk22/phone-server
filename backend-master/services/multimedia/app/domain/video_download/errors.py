from app.core.errors import ServiceError


class DownloadCancelled(Exception):
    pass


def job_not_found() -> ServiceError:
    return ServiceError("JOB_NOT_FOUND", "Không tìm thấy download job.", status_code=404)

import shutil

from app.core.errors import ServiceError


class FfmpegClient:
    @staticmethod
    def is_available() -> bool:
        return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

    def require_available(self) -> None:
        if not self.is_available():
            raise ServiceError(
                "VIDEO_PROCESSING_FAILED",
                "Máy chủ chưa cài đặt ffmpeg để xử lý định dạng này.",
                status_code=503,
            )

from __future__ import annotations

from fastapi import status
from yt_dlp.utils import DownloadError

from app.core.errors import ServiceError


def normalize_yt_dlp_error(
    exc: DownloadError,
    *,
    operation: str = "inspect",
) -> ServiceError:
    message = str(exc).lower()
    if "postprocessing" in message or "ffmpeg" in message or "ffprobe" in message:
        return ServiceError(
            "VIDEO_PROCESSING_FAILED",
            "Không thể xử lý file bằng ffmpeg.",
            status_code=502,
        )
    if "playlist" in message:
        return ServiceError("PLAYLIST_NOT_SUPPORTED", "Playlist chưa được hỗ trợ.")
    if "private" in message:
        return ServiceError("PRIVATE_CONTENT", "Nội dung này là riêng tư hoặc bị giới hạn quyền truy cập.", status_code=403)
    if "cookie" in message and "expired" in message:
        return ServiceError(
            "PROVIDER_SESSION_EXPIRED",
            "Phiên truy cập nguồn đã hết hạn.",
            status_code=403,
        )
    if "sign in" in message or "login" in message or "authentication" in message:
        return ServiceError(
            "PROVIDER_SESSION_REQUIRED",
            "Nguồn yêu cầu đăng nhập để truy cập nội dung.",
            status_code=403,
        )
    if "rate limit" in message or "too many requests" in message or "http error 429" in message:
        return ServiceError("RATE_LIMITED", "Nguồn đang giới hạn tần suất truy cập. Vui lòng thử lại sau.", status_code=429)
    if "unsupported url" in message or "no suitable extractor" in message:
        return ServiceError("VIDEO_SOURCE_UNSUPPORTED", "Nguồn video này chưa được hỗ trợ.")
    if "expired" in message or "signature" in message:
        return ServiceError(
            "VIDEO_SOURCE_EXPIRED",
            "Liên kết nguồn đã hết hạn. Vui lòng kiểm tra lại video.",
            status_code=410,
        )
    if "unavailable" in message or "removed" in message or "not available" in message:
        return ServiceError("VIDEO_UNAVAILABLE", "Video không khả dụng.", status_code=404)
    return ServiceError(
        "VIDEO_DOWNLOAD_FAILED" if operation == "download" else "VIDEO_INFO_EXTRACTION_FAILED",
        "Không thể tải dữ liệu video từ nguồn."
        if operation == "download"
        else "Không thể đọc dữ liệu video từ nguồn.",
        status_code=status.HTTP_502_BAD_GATEWAY,
    )

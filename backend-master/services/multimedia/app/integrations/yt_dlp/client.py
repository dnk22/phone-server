from __future__ import annotations

import ipaddress
import socket
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

from app.core.errors import ServiceError
from app.domain.video_download.models import InspectedVideo
from app.integrations.yt_dlp.errors import normalize_yt_dlp_error
from app.integrations.yt_dlp.mapper import map_inspection
from app.integrations.yt_dlp.options import download_options, inspect_options


class YtDlpClient:
    def __init__(self, affiliate_link: str | None) -> None:
        self._affiliate_link = affiliate_link

    def inspect(self, url: str) -> InspectedVideo:
        self._validate_public_target(url)
        try:
            with YoutubeDL(inspect_options()) as ydl:
                info = ydl.extract_info(url, download=False)
        except DownloadError as exc:
            raise normalize_yt_dlp_error(exc) from exc
        if not isinstance(info, dict):
            raise ServiceError("VIDEO_UNAVAILABLE", "Video không khả dụng.", status_code=404)
        if info.get("_type") in {"playlist", "multi_video"} or info.get("entries") is not None:
            raise ServiceError("PLAYLIST_NOT_SUPPORTED", "Playlist chưa được hỗ trợ.")
        return map_inspection(info, self._affiliate_link)

    def download(
        self,
        *,
        url: str,
        format_selector: str,
        output_dir: Path,
        progress_hook: Callable[[dict[str, Any]], None],
        audio_extension: str | None,
    ) -> None:
        options = download_options(
            output_dir=output_dir,
            format_selector=format_selector,
            progress_hook=progress_hook,
            audio_extension=audio_extension,
        )
        try:
            with YoutubeDL(options) as ydl:
                ydl.extract_info(url, download=True)
        except DownloadError as exc:
            raise normalize_yt_dlp_error(exc) from exc

    @staticmethod
    def _validate_public_target(url: str) -> None:
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ServiceError("INVALID_URL", "URL phải là địa chỉ HTTP hoặc HTTPS tuyệt đối.", field="url")
        hostname = parsed.hostname.rstrip(".").lower()
        if hostname == "localhost" or hostname.endswith((".localhost", ".local")):
            raise ServiceError("INVALID_URL", "URL nội bộ không được phép.", field="url")
        try:
            addresses = {item[4][0] for item in socket.getaddrinfo(hostname, parsed.port or 443)}
        except socket.gaierror as exc:
            raise ServiceError("INVALID_URL", "Không thể phân giải hostname của URL.", field="url") from exc
        for address in addresses:
            ip = ipaddress.ip_address(address)
            if not ip.is_global:
                raise ServiceError("INVALID_URL", "URL nội bộ hoặc private network không được phép.", field="url")

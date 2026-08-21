from __future__ import annotations

import logging
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qs, urlsplit

from app.domain.video_download.enums import DownloadStrategy
from app.domain.video_download.models import (
    AudioFormat,
    BackendDownloadTarget,
    DirectDownloadTarget,
    InspectedVideo,
    VideoFormat,
)

logger = logging.getLogger(__name__)

def _positive_int(value: object) -> int:
    try:
        result = int(float(value))
    except (TypeError, ValueError, OverflowError):
        return 0
    return max(result, 0)


def _optional_int(value: object) -> int | None:
    result = _positive_int(value)
    return result or None


def _size_text(size: int | None) -> str | None:
    if size is None:
        return None
    units = ("B", "KB", "MB", "GB", "TB")
    amount = float(size)
    unit = units[0]
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            break
        amount /= 1024
    return f"{amount:.1f} {unit}" if unit != "B" else f"{size} B"


def _codec_name(value: object) -> str:
    codec = str(value or "").lower()
    if any(item in codec for item in ("bytevc1", "hevc", "h265", "hev1", "hvc1")):
        return "H265"
    if any(item in codec for item in ("avc1", "h264")):
        return "H264"
    if "vp9" in codec or "vp09" in codec:
        return "VP9"
    if "av1" in codec or "av01" in codec:
        return "AV1"
    return codec.split(".", 1)[0].upper() if codec and codec != "none" else "NONE"


def _quality_label(width: int, height: int) -> str:
    edge = min(width, height)
    if edge >= 2160:
        return "4K"
    if edge >= 1440:
        return "QHD"
    if edge >= 1080:
        return "FHD"
    if edge >= 720:
        return "HD"
    return "SD"


def _source_name(info: dict[str, Any]) -> str:
    extractor = str(info.get("extractor_key") or info.get("extractor") or "unknown").lower()
    aliases = {
        "youtube": "youtube",
        "youtubewebarchive": "youtube",
        "tiktok": "tiktok",
        "facebook": "facebook",
        "instagram": "instagram",
        "twitter": "twitter",
        "x": "twitter",
    }
    return next((value for key, value in aliases.items() if key in extractor), extractor.split(":", 1)[0])


def _is_http_url(value: object) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlsplit(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.hostname)


def _clean_header_value(value: object, max_length: int) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip()
    if (
        not normalized
        or "\r" in normalized
        or "\n" in normalized
        or len(normalized) > max_length
    ):
        return None
    return normalized


def _requires_unsafe_browser_headers(raw_headers: object) -> bool:
    if not isinstance(raw_headers, Mapping):
        return False

    lookup = {
        str(key).lower(): value
        for key, value in raw_headers.items()
        if value is not None
    }
    browser_managed = {
        "accept",
        "accept-encoding",
        "accept-language",
        "cache-control",
        "origin",
        "pragma",
        "range",
        "referer",
        "sec-fetch-dest",
        "sec-fetch-mode",
        "sec-fetch-site",
        "sec-fetch-user",
        "user-agent",
    }
    return any(
        name not in browser_managed
        and _clean_header_value(value, 4096) is not None
        for name, value in lookup.items()
    )


def _expiry_from_url(url: str) -> datetime | None:
    parsed = urlsplit(url)
    query = parse_qs(parsed.query, keep_blank_values=False)
    for name in ("expires", "expire", "exp", "e", "x-expires"):
        values = query.get(name)
        if not values:
            continue
        try:
            timestamp = int(values[0])
            if timestamp > 10_000_000_000:
                timestamp //= 1000
            value = datetime.fromtimestamp(timestamp, tz=UTC)
        except (ValueError, OverflowError, OSError):
            continue
        if value.year >= 2000:
            return value
    return None


def _direct_eligible(*, protocol: str, ext: str, acodec: str, raw: dict[str, Any]) -> bool:
    return (
        acodec != "none"
        and protocol in {"http", "https"}
        and ext in {"mp4", "webm", "mov", "m4v"}
        and not raw.get("fragments")
        and not raw.get("manifest_url")
        and not _requires_unsafe_browser_headers(raw.get("http_headers"))
    )


def _audio_presets() -> tuple[AudioFormat, ...]:
    target = BackendDownloadTarget()
    return (
        AudioFormat(
            format_id="extract_audio_m4a_128",
            ext="M4A",
            quality="128 kbps",
            size_bytes=None,
            size_text=None,
            download=target,
        ),
        AudioFormat(
            format_id="extract_audio_mp3_128",
            ext="MP3",
            quality="128 kbps",
            size_bytes=None,
            size_text=None,
            download=target,
        ),
    )


def _map_video(raw: dict[str, Any]) -> VideoFormat | None:
    format_id = str(raw.get("format_id") or "").strip()
    url = raw.get("url")
    vcodec = str(raw.get("vcodec") or "none").lower()
    protocol = str(raw.get("protocol") or "").lower()
    width = _positive_int(raw.get("width"))
    height = _positive_int(raw.get("height"))
    if not format_id or not _is_http_url(url) or vcodec == "none" or not width or not height:
        return None
    if protocol in {"mhtml", "images"} or "storyboard" in str(raw.get("format_note") or "").lower():
        return None

    ext = str(raw.get("ext") or "mp4").lower()
    acodec = str(raw.get("acodec") or "none").lower()
    direct = _direct_eligible(protocol=protocol, ext=ext, acodec=acodec, raw=raw)
    size = _optional_int(raw.get("filesize")) or _optional_int(raw.get("filesize_approx"))
    strategy = DownloadStrategy.DIRECT if direct else DownloadStrategy.BACKEND
    item = VideoFormat(
        format_id=format_id,
        resolution=f"{width}x{height}",
        label=_quality_label(width, height),
        size_bytes=size,
        size_text=_size_text(size),
        vcodec=_codec_name(vcodec),
        acodec=_codec_name(acodec),
        ext=ext.upper(),
        download=DirectDownloadTarget(
            url=str(url),
            expires_at=_expiry_from_url(str(url)),
        )
        if direct
        else BackendDownloadTarget(),
    )
    parsed = urlsplit(str(url))
    logger.info(
        "Resolved video format.",
        extra={
            "provider_host": parsed.hostname,
            "format_id": format_id,
            "strategy": strategy,
            "media_path": _redacted_path(parsed.path),
        },
    )
    return item


def _redacted_path(path: str) -> str:
    parts = [part for part in path.split("/") if part]
    return "/" + "/".join(f"<segment-{len(part)}>" for part in parts)


def map_inspection(info: dict[str, Any]) -> InspectedVideo:
    mapped = [
        item
        for raw in info.get("formats") or ()
        if isinstance(raw, dict)
        if (item := _map_video(raw))
    ]
    mapped.sort(
        key=lambda item: (
            max(int(part) for part in item.resolution.split("x")),
            item.download.strategy == DownloadStrategy.DIRECT,
            item.size_bytes or 0,
        ),
        reverse=True,
    )

    deduplicated: list[VideoFormat] = []
    visible: set[tuple[str, str, str, DownloadStrategy]] = set()
    for item in mapped:
        key = (item.resolution, item.vcodec, item.ext, item.download.strategy)
        if key not in visible:
            visible.add(key)
            deduplicated.append(item)

    source = _source_name(info)
    return InspectedVideo(
        title=str(info.get("title") or "Untitled video"),
        thumbnail_url=str(info["thumbnail"]) if _is_http_url(info.get("thumbnail")) else None,
        preview_url=None,
        duration_seconds=_optional_int(info.get("duration")),
        uploader=str(info["uploader"]) if info.get("uploader") else None,
        description=str(info["description"]) if info.get("description") else None,
        videos=tuple(deduplicated),
        audios=_audio_presets(),
        source=source,
        raw_info=info,
    )

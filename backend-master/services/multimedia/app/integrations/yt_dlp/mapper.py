from __future__ import annotations

import mimetypes
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

from app.domain.video_download.enums import DeliveryMode
from app.domain.video_download.models import (
    AudioFormat,
    InspectedVideo,
    UpstreamRequestHeaders,
    VideoFormat,
)

AUDIO_PRESETS = (
    AudioFormat(format_id="extract_audio_m4a_128", ext="M4A", quality="128 kbps"),
    AudioFormat(format_id="extract_audio_mp3_128", ext="MP3", quality="128 kbps"),
)

HEADER_VALUE_LIMITS = {
    "user-agent": 1024,
    "referer": 4096,
    "origin": 4096,
}


def _positive_int(value: object) -> int:
    try:
        result = int(float(value))
    except (TypeError, ValueError, OverflowError):
        return 0
    return max(result, 0)


def _optional_int(value: object) -> int | None:
    result = _positive_int(value)
    return result or None


def _size_text(size: int) -> str:
    if not size:
        return ""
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
    return codec.split(".", 1)[0].upper() if codec and codec != "none" else "UNKNOWN"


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


def _normalize_stream_headers(raw_headers: object) -> UpstreamRequestHeaders | None:
    if not isinstance(raw_headers, Mapping):
        return None

    lookup = {
        str(key).lower(): value
        for key, value in raw_headers.items()
        if value is not None
    }
    headers = UpstreamRequestHeaders(
        user_agent=_clean_header_value(
            lookup.get("user-agent"), HEADER_VALUE_LIMITS["user-agent"]
        ),
        referer=_clean_header_value(
            lookup.get("referer"), HEADER_VALUE_LIMITS["referer"]
        ),
        origin=_clean_header_value(lookup.get("origin"), HEADER_VALUE_LIMITS["origin"]),
    )
    if not any((headers.user_agent, headers.referer, headers.origin)):
        return None
    return headers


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
    direct = acodec != "none" and protocol in {"http", "https"}
    size = _positive_int(raw.get("filesize")) or _positive_int(raw.get("filesize_approx"))
    return VideoFormat(
        format_id=format_id,
        resolution=f"{width}x{height}",
        label=_quality_label(width, height),
        is_render=not direct,
        delivery_mode=DeliveryMode.DIRECT if direct else DeliveryMode.PROCESSING,
        size_bytes=size,
        size_text=_size_text(size),
        vcodec=_codec_name(vcodec),
        ext=ext.upper(),
        upstream_url=str(url),
        content_type=mimetypes.guess_type(f"file.{ext}")[0] or "application/octet-stream",
        upstream_headers=_normalize_stream_headers(raw.get("http_headers")),
    )


def map_inspection(info: dict[str, Any], affiliate_link: str | None) -> InspectedVideo:
    mapped = [item for raw in info.get("formats") or () if isinstance(raw, dict) if (item := _map_video(raw))]
    mapped.sort(
        key=lambda item: (
            max(int(part) for part in item.resolution.split("x")),
            item.delivery_mode == DeliveryMode.DIRECT,
            item.size_bytes,
        ),
        reverse=True,
    )

    deduplicated: list[VideoFormat] = []
    visible: set[tuple[str, str, str, DeliveryMode]] = set()
    for item in mapped:
        key = (item.resolution, item.vcodec, item.ext, item.delivery_mode)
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
        audios=AUDIO_PRESETS,
        source=source,
        is_tiktok=source == "tiktok",
        affiliate_link=affiliate_link,
        raw_info=info,
    )

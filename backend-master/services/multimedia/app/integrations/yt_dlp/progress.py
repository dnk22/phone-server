from __future__ import annotations

from typing import Any, Callable

from app.domain.video_download.errors import DownloadCancelled


def create_progress_hook(
    *,
    is_cancelled: Callable[[], bool],
    update: Callable[..., None],
) -> Callable[[dict[str, Any]], None]:
    def hook(payload: dict[str, Any]) -> None:
        if is_cancelled():
            raise DownloadCancelled("Download cancelled")
        status = payload.get("status")
        downloaded = _number(payload.get("downloaded_bytes"))
        total = _number(payload.get("total_bytes")) or _number(payload.get("total_bytes_estimate"))
        progress = min(downloaded / total * 100, 99.0) if total else 0.0
        update(
            progress=progress,
            downloaded_bytes=int(downloaded),
            total_bytes=int(total),
            speed=_optional_number(payload.get("speed")),
            eta=_optional_int(payload.get("eta")),
            post_processing=status == "finished",
        )

    return hook


def _number(value: object) -> float:
    try:
        return max(float(value), 0.0)
    except (TypeError, ValueError, OverflowError):
        return 0.0


def _optional_number(value: object) -> float | None:
    result = _number(value)
    return result or None


def _optional_int(value: object) -> int | None:
    result = int(_number(value))
    return result or None

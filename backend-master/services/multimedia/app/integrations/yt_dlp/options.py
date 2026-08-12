from __future__ import annotations

from pathlib import Path
from typing import Any, Callable


def inspect_options() -> dict[str, Any]:
    return {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
        "extract_flat": False,
        "cachedir": False,
        "socket_timeout": 20,
    }


def download_options(
    *,
    output_dir: Path,
    format_selector: str,
    progress_hook: Callable[[dict[str, Any]], None],
    audio_extension: str | None,
) -> dict[str, Any]:
    options: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "cachedir": False,
        "socket_timeout": 30,
        "format": format_selector,
        "outtmpl": str(output_dir / "%(id)s.%(ext)s"),
        "progress_hooks": [progress_hook],
        "overwrites": True,
        "continuedl": False,
    }
    if audio_extension:
        options["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": audio_extension,
                "preferredquality": "128",
            }
        ]
    else:
        options["merge_output_format"] = "mp4"
    return options

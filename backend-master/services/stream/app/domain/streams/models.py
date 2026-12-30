from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

StreamTransport = Literal["adb_usb", "adb_tcpip", "adb_overlay"]

StreamProfile = Literal["preview", "focus"]


@dataclass(slots=True)
class StreamSession:
    session_id: str
    device_id: str
    transport: StreamTransport
    profile: StreamProfile
    status: str
    viewer_ws_url: str
    viewer_token: str
    viewer_expires_at: datetime
    allow_control: bool

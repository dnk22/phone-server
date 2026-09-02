from __future__ import annotations

import socket
import subprocess
import uuid
from dataclasses import dataclass

from app.core.config import Settings


@dataclass(frozen=True, slots=True)
class DeviceIdentity:
    worker_id: str
    device_id: str
    physical_id: str


def resolve_identity(settings: Settings) -> DeviceIdentity:
    host = socket.gethostname()
    machine = uuid.uuid5(uuid.NAMESPACE_DNS, host).hex[:16]
    device_id = settings.device_id or f"device-{machine}"
    return DeviceIdentity(
        worker_id=settings.worker_id or f"worker-{machine}",
        device_id=device_id,
        physical_id=settings.physical_id or _android_serial() or device_id,
    )


def _android_serial() -> str | None:
    try:
        result = subprocess.run(
            ["getprop", "ro.serialno"],
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None

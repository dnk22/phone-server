"""Opt-in, local read-only Magisk telemetry. Never accepts remote commands."""

import shutil
import subprocess
import time
from typing import Literal

Read = Literal["cpu", "battery"]

# Constant commands and absolute Android binary paths inside the root shell.
_COMMANDS = {
    "cpu": "/system/bin/cat /proc/stat",
    "battery": "/system/bin/dumpsys battery",
}
_PROBE = "/system/bin/id -u"


class RootTelemetry:
    def __init__(self, enabled: bool = False) -> None:
        self.enabled = enabled
        self.available: bool | None = None if enabled else False
        self._retry_at = 0.0
        self._su: str | None = None
        self._source_retry_at: dict[str, float] = {}

    def _run(self, command: str) -> str | None:
        if not self._su:
            return None
        try:
            result = subprocess.run(
                [self._su, "-c", command],
                check=False,
                capture_output=True,
                text=True,
                errors="replace",
                stdin=subprocess.DEVNULL,
                timeout=3,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        return result.stdout if result.returncode == 0 else None

    def _failed(self) -> None:
        self.available = False
        self._retry_at = time.monotonic() + 60

    def read(self, source: Read) -> str | None:
        command = _COMMANDS.get(source)
        if not self.enabled or command is None:
            return None
        now = time.monotonic()
        if now < self._retry_at or now < self._source_retry_at.get(source, 0.0):
            return None
        if not self.available:
            self._su = shutil.which("su")
            if (self._run(_PROBE) or "").strip() != "0":
                self._failed()
                return None
            self.available = True
        output = self._run(command)
        if output is None:
            # A missing Battery service must not suppress CPU collection.
            self._source_retry_at[source] = time.monotonic() + 60
            self.available = None
        return output

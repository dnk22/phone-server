from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime

from app.application.devices.reachability import AdbReachabilityResolver
from app.application.devices.registry import DeviceRegistry
from app.core.errors import ServiceError
from app.integrations.adb.client import AdbClient, AdbCommandError

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@dataclass(frozen=True, slots=True)
class DeviceScreenshot:
    content: bytes
    filename: str


class DeviceActionService:
    def __init__(
        self,
        *,
        devices: DeviceRegistry,
        reachability: AdbReachabilityResolver,
        adb: AdbClient,
    ) -> None:
        self._devices = devices
        self._reachability = reachability
        self._adb = adb

    async def restart(self, device_id: str) -> None:
        device = await self._devices.get(device_id)
        target = await self._reachability.resolve(device)
        try:
            await self._adb.reboot(target.adb_target)
        except AdbCommandError as exc:
            raise ServiceError(
                "DEVICE_RESTART_FAILED",
                "The device restart command could not be sent.",
                status_code=502,
            ) from exc

    async def screenshot(self, device_id: str) -> DeviceScreenshot:
        device = await self._devices.get(device_id)
        target = await self._reachability.resolve(device)
        try:
            content = await self._adb.screenshot(target.adb_target)
        except AdbCommandError as exc:
            raise ServiceError(
                "SCREENSHOT_FAILED",
                "The device screenshot could not be captured.",
                status_code=502,
            ) from exc
        if not content.startswith(_PNG_SIGNATURE):
            raise ServiceError(
                "SCREENSHOT_FAILED",
                "The device returned an invalid screenshot.",
                status_code=502,
            )
        return DeviceScreenshot(
            content=content,
            filename=_screenshot_filename(device.name),
        )


def _screenshot_filename(device_name: str) -> str:
    safe_name = re.sub(r"[^a-zA-Z0-9]+", "-", device_name).strip("-").lower()
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return f"{safe_name or 'device'}-{timestamp}.png"

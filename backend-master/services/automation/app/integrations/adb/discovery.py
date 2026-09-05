from __future__ import annotations

import asyncio
import logging
from contextlib import suppress

from app.application.devices.registry import DeviceRegistry
from app.integrations.adb.client import AdbClient, AdbCommandError
from app.integrations.adb.health import AdbHealthCollector

logger = logging.getLogger(__name__)


class AdbDiscovery:
    def __init__(
        self,
        client: AdbClient,
        registry: DeviceRegistry,
        health: AdbHealthCollector,
        interval_seconds: float,
    ) -> None:
        self._client = client
        self._registry = registry
        self._health = health
        self._interval_seconds = interval_seconds
        self._known_serials: set[str] = set()
        self._task: asyncio.Task[None] | None = None
        self.available = False
        self.authorized_devices = 0
        self.unauthorized_devices = 0
        self.last_error: str | None = None

    def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._run(), name="adb-discovery")

    async def close(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with suppress(asyncio.CancelledError):
            await self._task
        self._task = None

    def status(self) -> dict[str, object]:
        return {
            "status": "available" if self.available else "degraded",
            "authorized_devices": self.authorized_devices,
            "unauthorized_devices": self.unauthorized_devices,
            "error": self.last_error,
        }

    async def scan_once(self) -> None:
        try:
            states = await self._client.devices()
        except AdbCommandError as exc:
            message = str(exc)
            self.available = False
            if self.last_error != message:
                logger.warning("ADB discovery is degraded: %s", message)
            self.last_error = message
            return

        self.available = True
        self.last_error = None
        usb_states = [state for state in states if ":" not in state.serial]
        authorized = {state.serial for state in usb_states if state.state == "device"}
        self.unauthorized_devices = sum(state.state == "unauthorized" for state in usb_states)
        probed: set[str] = set()
        for serial in authorized:
            try:
                await self._registry.upsert_adb(await self._client.probe(serial))
                health = await self._health.refresh(serial)
                if health is not None:
                    await self._registry.update_adb_health(serial, health)
                probed.add(serial)
            except AdbCommandError as exc:
                logger.warning("ADB device probe failed.", extra={"adb_serial": serial, "error": str(exc)})
        for serial in self._known_serials - probed:
            self._health.remove(serial)
            await self._registry.remove_adb(serial)
        self._known_serials = probed
        self.authorized_devices = len(probed)

    async def _run(self) -> None:
        while True:
            await self.scan_once()
            await asyncio.sleep(self._interval_seconds)

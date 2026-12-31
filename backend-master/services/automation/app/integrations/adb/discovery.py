from __future__ import annotations

import asyncio
import logging
import re
from contextlib import suppress
from urllib.parse import urlsplit

import httpx

from app.application.devices.registry import DeviceRegistry
from app.core.errors import ServiceError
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
        *,
        core_url: str = "http://127.0.0.1:8000",
        internal_key: str = "",
    ) -> None:
        self._client = client
        self._registry = registry
        self._health = health
        self._interval_seconds = interval_seconds
        self._core_url = core_url.rstrip("/")
        self._internal_key = internal_key
        self._aliases_loaded = not internal_key
        self._known_serials: set[str] = set()
        from app.integrations.provisioning.reverse import ReverseManager
        self._reverse = ReverseManager()
        self._task: asyncio.Task[None] | None = None
        self._http = None
        self.available = False
        self.authorized_devices = 0
        self.unauthorized_devices = 0
        self.last_error: str | None = None

    def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._run(), name="adb-discovery")

    async def close(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task
            self._task = None
            await self._reverse.close()
        if self._http is not None:
            await self._http.aclose()
            self._http = None

    def status(self) -> dict[str, object]:
        return {
            "status": "available" if self.available else "degraded",
            "authorized_devices": self.authorized_devices,
            "unauthorized_devices": self.unauthorized_devices,
            "error": self.last_error,
        }

    async def _load_usb_aliases(self) -> bool:
        if not self._internal_key:
            return True
        try:
            url = urlsplit(self._core_url)
            if (
                url.scheme not in ("http", "https")
                or url.hostname not in ("localhost", "127.0.0.1", "::1")
                or url.username is not None
                or url.path
                or url.query
                or url.fragment
                or len(self._internal_key) < 32
            ):
                raise ValueError("Invalid internal Core configuration")
            if self._http is None:
                self._http = httpx.AsyncClient(timeout=3, trust_env=False)
            response = await self._http.get(
                self._core_url + "/internal/agent-usb-links",
                headers={"Authorization": "Bearer " + self._internal_key},
            )
            response.raise_for_status()
            aliases = response.json()
            if (
                not isinstance(aliases, dict)
                or any(
                    not isinstance(value, str)
                    or not re.fullmatch(r"device-[a-f0-9]{20}", key)
                    or not re.fullmatch(r"device-[a-f0-9]{20}", value)
                    for key, value in aliases.items()
                )
                or len(set(aliases.values())) != len(aliases)
            ):
                raise ValueError("Invalid USB association map")
            await self._registry.configure_usb_aliases(aliases)
            self._aliases_loaded = True
            return True
        except (httpx.HTTPError, ValueError, RuntimeError):
            # Do not publish a second canonical ID during a cold start.
            await self._registry.invalidate_usb_associations()
            self.available = False
            self.last_error = "Master USB associations unavailable"
            return False

    async def scan_once(self) -> None:
        if not await self._load_usb_aliases():
            await self._clear()
            return
        try:
            states = await self._client.devices()
        except AdbCommandError as exc:
            message = str(exc)
            self.available = False
            if self.last_error != message:
                logger.warning("ADB discovery is degraded: %s", message)
            await self._clear()
            self.last_error = message
            return

        self.available = True
        self.last_error = None
        usb_states = [state for state in states if state.is_usb and ":" not in state.serial]
        authorized = {state.serial for state in usb_states if state.state == "device"}
        self.unauthorized_devices = sum(
            state.state == "unauthorized" for state in usb_states
        )
        probed: set[str] = set()
        for serial in authorized:
            try:
                await self._registry.upsert_adb(await self._client.probe(serial))
                health = await self._health.refresh(serial)
                if health is not None:
                    await self._registry.update_adb_health(serial, health)
                probed.add(serial)
            except ServiceError:
                self.available = False
                self.last_error = "USB identity conflict"
                logger.warning("USB identity conflict; device not published")
            except AdbCommandError as exc:
                logger.warning(
                    "ADB device probe failed.",
                    extra={"adb_serial": serial, "error": str(exc)},
                )
        for serial in self._known_serials - probed:
            self._health.remove(serial)
            await self._registry.remove_adb(serial)
        self._known_serials = probed
        self.authorized_devices = len(probed)
        await self._reverse.reconcile(await self._registry.list())

    async def _clear(self):
        for serial in self._known_serials:
            self._health.remove(serial)
            await self._registry.remove_adb(serial)
        self._known_serials.clear()
        self.authorized_devices = 0
        await self._reverse.reconcile([])

    async def _run(self) -> None:
        while True:
            await self.scan_once()
            await asyncio.sleep(self._interval_seconds)

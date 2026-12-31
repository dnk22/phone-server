from __future__ import annotations

from functools import lru_cache

from app.application.devices.actions import DeviceActionService
from app.application.devices.reachability import AdbReachabilityResolver
from app.application.devices.registry import DeviceRegistry
from app.core.config import get_settings
from app.integrations.adb.client import AdbClient
from app.integrations.adb.discovery import AdbDiscovery
from app.integrations.adb.health import AdbHealthCollector


class Container:
    def __init__(self) -> None:
        settings = get_settings()
        self.devices = DeviceRegistry()
        self.adb = AdbClient(settings.ADB_PATH, settings.ADB_COMMAND_TIMEOUT_SECONDS)
        self.adb_health = AdbHealthCollector(
            self.adb,
            refresh_seconds=settings.ADB_HEALTH_REFRESH_SECONDS,
            storage_refresh_seconds=settings.ADB_STORAGE_HEALTH_REFRESH_SECONDS,
        )
        self.adb_discovery = AdbDiscovery(
            self.adb,
            self.devices,
            self.adb_health,
            settings.ADB_DISCOVERY_INTERVAL_SECONDS,
            core_url=settings.CORE_INTERNAL_URL,
            internal_key=settings.AGENT_INTERNAL_KEY,
        )
        self.reachability = AdbReachabilityResolver(self.adb)
        self.device_actions = DeviceActionService(
            devices=self.devices,
            reachability=self.reachability,
            adb=self.adb,
        )

    async def close(self) -> None:
        await self.reachability.close()
        from app.application.devices.network_policy import policy
        await policy.close()
        await self.adb_discovery.close()


@lru_cache
def get_container() -> Container:
    return Container()


async def close_container() -> None:
    if get_container.cache_info().currsize:
        await get_container().close()
        get_container.cache_clear()

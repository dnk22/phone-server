from __future__ import annotations

from functools import lru_cache

from app.application.devices.reachability import AdbReachabilityResolver
from app.application.devices.registry import DeviceRegistry
from app.application.devices.actions import DeviceActionService
from app.application.streams.service import StreamService
from app.core.config import get_settings
from app.integrations.adb.client import AdbClient
from app.integrations.adb.discovery import AdbDiscovery
from app.integrations.adb.health import AdbHealthCollector
from app.integrations.device_agents.connections import DeviceAgentConnections
from app.integrations.stream_gateway.client import StreamGatewayClient
from app.integrations.stream_producer.client import StreamProducerClient


class Container:
    def __init__(self) -> None:
        settings = get_settings()
        self.devices = DeviceRegistry()
        self.connections = DeviceAgentConnections()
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
        )
        self.reachability = AdbReachabilityResolver(self.adb)
        self.device_actions = DeviceActionService(
            devices=self.devices,
            reachability=self.reachability,
            adb=self.adb,
        )
        self.gateway = StreamGatewayClient(
            base_url=settings.SCREEN_STREAM_GATEWAY_INTERNAL_URL,
            internal_token=settings.SCREEN_STREAM_INTERNAL_TOKEN,
            timeout_seconds=settings.SCREEN_STREAM_GATEWAY_TIMEOUT_SECONDS,
        )
        self.producer = StreamProducerClient(
            settings.SCREEN_STREAM_PRODUCER_SOCKET_PATH,
            settings.SCREEN_STREAM_PRODUCER_TIMEOUT_SECONDS,
        )
        self.streams = StreamService(
            devices=self.devices,
            reachability=self.reachability,
            gateway=self.gateway,
            producer=self.producer,
            settings=settings,
        )

    async def close(self) -> None:
        await self.adb_discovery.close()
        await self.gateway.close()


@lru_cache
def get_container() -> Container:
    return Container()


async def close_container() -> None:
    if get_container.cache_info().currsize:
        await get_container().close()
        get_container.cache_clear()

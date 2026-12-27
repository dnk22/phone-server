from functools import lru_cache

from app.application.streams.service import StreamService
from app.core.config import get_settings
from app.integrations.stream_gateway.client import StreamGatewayClient
from app.integrations.stream_producer.client import StreamProducerClient
from app.integrations.targets import TargetClient


class Container:
    def __init__(self) -> None:
        settings = get_settings()
        self.targets = TargetClient(settings)
        self.gateway = StreamGatewayClient(
            base_url=settings.SCREEN_STREAM_GATEWAY_INTERNAL_URL,
            internal_token=settings.SCREEN_STREAM_INTERNAL_TOKEN,
            timeout_seconds=settings.SCREEN_STREAM_GATEWAY_TIMEOUT_SECONDS,
        )
        self.producer = StreamProducerClient(settings.SCREEN_STREAM_PRODUCER_SOCKET_PATH, settings.SCREEN_STREAM_PRODUCER_TIMEOUT_SECONDS)
        self.streams = StreamService(targets=self.targets, gateway=self.gateway, producer=self.producer, settings=settings)

    async def close(self) -> None:
        await self.streams.close()
        await self.targets.close()
        await self.gateway.close()


@lru_cache
def get_container() -> Container:
    return Container()


async def close_container() -> None:
    if get_container.cache_info().currsize:
        await get_container().close()
        get_container.cache_clear()

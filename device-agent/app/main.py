from __future__ import annotations

import asyncio
import logging

from app.core.config import Settings
from app.execution.handlers.messages import WorkerMessageHandler
from app.toolkit.connection.client import WorkerConnection
from app.toolkit.device_info.provider import registration_payload
from app.toolkit.discovery.master import resolve_master_url
from app.toolkit.identity.device_identity import resolve_identity
from app.toolkit.registration.client import register

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run() -> None:
    settings = Settings()
    identity = resolve_identity(settings)
    payload = registration_payload(settings, identity)
    connection = WorkerConnection(WorkerMessageHandler(), settings)
    delay = 1
    while True:
        try:
            registration = await register(
                resolve_master_url(settings),
                settings.bootstrap_token,
                payload,
            )
            delay = 1
            await connection.connect(registration)
        except Exception as exc:
            logger.warning("Worker disconnected; reconnecting.", extra={"error": str(exc), "retry_seconds": delay})
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30)


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass

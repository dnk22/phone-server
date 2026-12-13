import asyncio
import logging
import os
import time

from app.connection import delay, session
from app.core.config import Settings
from app.enrollment import enroll
from app.modules.snapshot import collect


async def run():
    settings = Settings.load()
    cache = {}
    counter = 0
    async with asyncio.TaskGroup() as group:
        group.create_task(collect(settings, cache))
        while True:
            start = time.monotonic()
            try:
                state = await asyncio.to_thread(enroll, settings)
                while not cache:
                    await asyncio.sleep(0.2)
                await session(settings, state, cache)
            except Exception:
                logging.warning("Agent disconnected; retrying")
            counter = 0 if time.monotonic() - start > 40 else counter + 1
            await asyncio.sleep(delay(counter))


if __name__ == "__main__":
    os.umask(0o077)
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("websockets").setLevel(logging.CRITICAL)
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass
    except Exception:
        raise SystemExit("Check Agent configuration")

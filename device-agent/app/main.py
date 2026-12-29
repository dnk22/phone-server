import asyncio
import logging
import os
import time

from app.connection import delay, session
from app.connection_manager import EndpointRotation
from app.master_trust import persist_trust, trust
from app.core.config import Settings
from app.enrollment import enroll
from app.modules.snapshot import collect


async def run():
    settings = Settings.load()
    cache = {}
    counter = 0
    rotation = EndpointRotation()
    pending_profile = None
    pending_agent = None
    async with asyncio.TaskGroup() as group:
        group.create_task(collect(settings, cache))
        while True:
            start = time.monotonic()
            target = None
            try:
                state = await asyncio.to_thread(enroll, settings)
                if pending_agent != state["agent_id"]:
                    pending_profile = None
                    pending_agent = state["agent_id"]
                if pending_profile is None:
                    pending_profile = await asyncio.to_thread(trust, settings, state)
                pinned = pending_profile
                target = rotation.choose(settings, state, pinned)
                while not cache:
                    await asyncio.sleep(0.2)
                def ready(endpoint):
                    if pinned is not None:
                        persist_trust(settings, state, pinned)
                    rotation.ready(endpoint)
                await session(target, state, cache, pinned, ready)
            except Exception:
                logging.warning("Agent disconnected; retrying")
            if target is not None:
                rotation.failed_at(target.origin)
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

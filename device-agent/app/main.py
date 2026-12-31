import asyncio
import logging
import os
import time

from app.connection import delay, session
from app.connection_manager import EndpointRotation
from app.master_trust import approved_bootstrap, persist_trust, read_profile, trust
from app.identity import identity
from app.discovery import discover
from app.core.config import Settings
from app.enrollment import enroll
from app.modules.snapshot import collect


async def route(settings, state, pinned, rotation):
    preferred = rotation.preferred_before_discovery(settings, state, pinned)
    if preferred is not None:
        return preferred
    return rotation.choose(settings, state, pinned, await discover(settings, pinned))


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
            connected = False
            try:
                state = await asyncio.to_thread(identity, settings.home / "state/identity.json")
                stored = await asyncio.to_thread(read_profile, settings.home / "state/master-trust.json", state["agent_id"])
                if "credential" not in state:
                    if stored is None:
                        stored = await asyncio.to_thread(approved_bootstrap, settings, state)
                    if stored is not None:
                        target = await route(settings, state, stored, rotation)
                    else:
                        target = settings
                    state = await asyncio.to_thread(enroll, target)
                if pending_agent != state["agent_id"]:
                    pending_profile = None
                    pending_agent = state["agent_id"]
                if pending_profile is None:
                    pending_profile = await asyncio.to_thread(trust, settings, state)
                pinned = pending_profile
                # Newly migrated legacy trust is not eligible for discovery or USB
                # until a ready acknowledgement has persisted it on disk.
                durable = await asyncio.to_thread(read_profile, settings.home / "state/master-trust.json", state["agent_id"])
                if durable is None:
                    target = settings
                else:
                    target = await route(settings, state, durable, rotation)
                while not cache:
                    await asyncio.sleep(0.2)
                def ready(endpoint):
                    nonlocal connected
                    connected = True
                    if pinned is not None:
                        persist_trust(settings, state, pinned)
                    rotation.ready(endpoint, target)
                await session(target, state, cache, pinned, ready)
            except Exception:
                logging.warning("Agent disconnected; retrying")
            if target is not None and not (connected and time.monotonic() - start > 40):
                rotation.failed_at(target)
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

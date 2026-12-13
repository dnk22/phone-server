import asyncio
import json
import random
import time
from uuid import UUID

from websockets.asyncio.client import connect

from app.execution.dispatcher import dispatch


class DirectConnection(connect):
    def process_redirect(self, exc):
        return exc


def delay(attempt):
    return random.uniform(0.5, 1) * min(60, 2 ** min(attempt, 6))


async def session(settings, state, cache):
    async with DirectConnection(
        settings.websocket(state["ws_path"]),
        ssl=settings.tls(),
        additional_headers={"Authorization": "Bearer " + state["credential"]},
        proxy=None,
        open_timeout=8,
        close_timeout=3,
        max_size=65536,
        max_queue=8,
        ping_interval=10,
        ping_timeout=10,
    ) as ws:
        hello = json.loads(await asyncio.wait_for(ws.recv(), 8))
        ids = {
            "protocol_version": 2,
            "agent_id": state["agent_id"],
            "device_id": state["device_id"],
            "session_id": str(UUID(hello["session_id"])),
        }

        def check(msg, kind):
            if (
                not isinstance(msg, dict)
                or msg.get("type") != kind
                or any(msg.get(k) != v for k, v in ids.items())
            ):
                raise ValueError("Unexpected message")

        check(hello, "hello")
        lock = asyncio.Lock()

        async def send(kind, **data):
            async with lock:
                await asyncio.wait_for(
                    ws.send(json.dumps(dict(ids, type=kind, **data), allow_nan=False)),
                    5,
                )

        await send("ready", snapshot=cache)
        check(json.loads(await asyncio.wait_for(ws.recv(), 8)), "ready.ack")

        async def heartbeat():
            while True:
                await asyncio.sleep(10)
                await send("heartbeat", snapshot=cache)

        async def execute(msg):
            try:
                remaining = min(10, msg["deadline"] - time.time())
                if remaining <= 0:
                    raise ValueError()
                value = await asyncio.wait_for(
                    asyncio.to_thread(
                        dispatch, msg["action"], msg["params"], settings, cache
                    ),
                    remaining,
                )
                await send(
                    "command.result",
                    command_id=msg["command_id"],
                    ok=True,
                    result=value,
                )
            except (KeyError, ValueError, OSError, TypeError, TimeoutError):
                await send(
                    "command.result", command_id=msg["command_id"], ok=False, result={}
                )

        seen = {}
        running = set()
        async with asyncio.TaskGroup() as group:
            group.create_task(heartbeat())
            while True:
                msg = json.loads(await ws.recv())
                check(msg, "command")
                cid = str(UUID(msg["command_id"]))
                now = time.time()
                seen = {k: v for k, v in seen.items() if v >= now}
                if (
                    cid in seen
                    or len(seen) >= 128
                    or len(running) >= 4
                    or not now < msg["deadline"] <= now + 30
                ):
                    await send("command.result", command_id=cid, ok=False, result={})
                    continue
                seen[cid] = msg["deadline"]
                task = group.create_task(execute(msg))
                running.add(task)
                task.add_done_callback(running.discard)

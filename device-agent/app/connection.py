import asyncio
import json
import ipaddress
import random
import time
from uuid import UUID
from urllib.parse import urlsplit

from websockets.asyncio.client import connect

from app.execution.dispatcher import dispatch
from app.master_trust import PATH, prove, https_origin
from app.modules.snapshot import network


class DirectConnection(connect):
    def process_redirect(self, exc):
        return exc


def dial_options(settings, pinned):
    if settings.dial_host is None and settings.dial_port is None:
        return {}
    if not pinned or not settings.origin.startswith("https://"):
        raise ValueError("Verified HTTPS required for dial override")
    address = ipaddress.IPv4Address(settings.dial_host)
    url = urlsplit(https_origin(settings.origin))
    options = {}
    if settings.route_source == "usb_reverse":
        if str(address) != "127.0.0.1" or settings.dial_port != 18443:
            raise ValueError("Invalid USB route")
    elif settings.route_source == "discovery":
        from app.discovery import lan_interface
        if settings.dial_expires is None or settings.dial_expires <= time.monotonic():
            raise ValueError("LAN hint expired")
        local = lan_interface(settings.route_interface)
        if address not in local.network or address in (local.ip, local.network.network_address, local.network.broadcast_address) or settings.dial_port != (url.port or 443):
            raise ValueError("Invalid LAN route")
        options["local_addr"] = (str(local.ip), 0)
    elif settings.route_source == "tailscale":
        from app.overlay_route import overlay_ip
        if (overlay_ip(settings.dial_host) == overlay_ip(settings.dial_source)
                or settings.dial_port != (url.port or 443)):
            raise ValueError("Invalid overlay route")
        options["local_addr"] = (settings.dial_source, 0)
    else:
        raise ValueError("Invalid dial override")
    return {"host": str(address), "port": settings.dial_port,
            "server_hostname": url.hostname, **options}


def delay(attempt):
    return random.uniform(0.5, 1) * min(60, 2 ** min(attempt, 6))


async def session(settings, state, cache, pinned=None, on_ready=None):
    target = "wss" + settings.origin[5:] + PATH if pinned else settings.websocket(state["ws_path"])
    async with DirectConnection(
        target,
        ssl=settings.tls(),
        additional_headers=None if pinned else {"Authorization": "Bearer " + state["credential"]},
        proxy=None,
        open_timeout=8,
        close_timeout=3,
        max_size=65536,
        max_queue=8,
        ping_interval=10,
        ping_timeout=10,
        **dial_options(settings, pinned),
    ) as ws:
        if settings.route_source == "tailscale":
            if (not ws.local_address or not ws.remote_address or
                    ws.local_address[0] != settings.dial_source or ws.remote_address[0] != settings.dial_host):
                raise ValueError("Overlay socket binding changed")
        if pinned:
            await prove(ws, pinned, settings.origin, state["credential"])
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

        async def payload():
            # Refresh the network immediately on ready/heartbeat, using the
            # actual socket source address rather than the previous origin.
            value = dict(cache)
            local = ws.local_address
            if not isinstance(local, tuple) or not local:
                raise ValueError("Missing socket address")
            value["network"] = await asyncio.to_thread(network, settings, local[0])
            original = settings.origin == state["origin"]
            if pinned:
                original = state["origin"].startswith("https://") and https_origin(settings.origin) == https_origin(state["origin"])
                remote = ws.remote_address
                is_private_peer = isinstance(remote, tuple) and bool(remote) and any(
                    ipaddress.ip_address(remote[0]) in ipaddress.ip_network(cidr)
                    for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
                )
                original = original and is_private_peer
                if settings.route_source == "discovery" or (settings.route_source == "configured" and settings.discovery_enabled):
                    try:
                        from app.discovery import lan_interface
                        scope = await asyncio.to_thread(lan_interface, settings.route_interface or settings.discovery_interface)
                        original = (ipaddress.ip_address(remote[0]) in scope.network
                                    and local[0] == str(scope.ip)
                                    and (settings.dial_host is None or remote[0] == settings.dial_host))
                    except (ImportError, OSError, ValueError, TypeError, IndexError):
                        original = False
                if settings.route_source in ("usb_reverse", "tailscale"):
                    original = False
            # Route metadata is optional and not remote SSH/ADB authority.
            if pinned and (settings.route_source != "configured" or settings.discovery_enabled or settings.usb_reverse_enabled):
                value["network"]["management_route"] = settings.route_source
                value["network"]["management_peer"] = ws.remote_address[0]
                value["network"]["management_local"] = local[0]
                if settings.route_source == "usb_reverse" or (settings.route_source == "discovery" and not original):
                    value["network"]["active_address"] = None
            if not original or value["device"]["link"] == "wan":
                # Until provider-specific LAN/overlay proof is implemented,
                # alternate origins must not enable private LAN ADB probing.
                value["device"] = {**value["device"], "link": "wan"}
                value["network"]["lan_ip_candidate"] = None
                if settings.route_source == "tailscale":
                    value["network"]["adb_tcpip_ready"] = False
            return value

        await send("ready", snapshot=await payload())
        check(json.loads(await asyncio.wait_for(ws.recv(), 8)), "ready.ack")
        if on_ready:
            on_ready(settings.origin)

        async def heartbeat():
            while True:
                await asyncio.sleep(10)
                await send("heartbeat", snapshot=await payload())

        async def execute(msg):
            try:
                remaining = min(10, msg["deadline"] - time.time())
                if remaining <= 0:
                    raise ValueError()
                async def execute_fresh():
                    data = await payload() if msg["action"] in ("network.status", "device.info") else cache
                    return await asyncio.to_thread(dispatch, msg["action"], msg["params"], settings, data)

                value = await asyncio.wait_for(execute_fresh(), remaining)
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

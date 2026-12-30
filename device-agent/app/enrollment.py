import asyncio
import http.client
import json
import re
from urllib.parse import urlsplit

from app.identity import identity, save


def enroll(settings):
    path = settings.home / "state/identity.json"
    state = identity(path)
    from app.master_trust import approved_bootstrap, read_profile
    pinned = read_profile(settings.home / "state/master-trust.json", state["agent_id"])
    if state.get("origin", settings.origin) != settings.origin and pinned is None:
        raise ValueError("Master changed; authenticated trust migration required")
    token = settings.home / "config/enrollment"
    if "credential" in state:
        settings.websocket(state["ws_path"])
        return state
    if token.is_symlink() or token.stat().st_mode & 0o077:
        raise ValueError("Enrollment token must be private")
    if pinned is None:
        pinned = approved_bootstrap(settings, state)
    if (settings.discovery_enabled or settings.usb_reverse_enabled or settings.dial_host is not None) and pinned is None:
        raise ValueError("Approved Master profile required for assisted enrollment")
    if pinned:
        payload = asyncio.run(verified_enroll(settings, pinned, state, token.read_text().strip()))
        return complete(settings, state, payload, path, token)
    url = urlsplit(settings.origin)
    client = (
        http.client.HTTPSConnection(
            url.hostname, url.port, timeout=8, context=settings.tls()
        )
        if url.scheme == "https"
        else http.client.HTTPConnection(url.hostname, url.port, timeout=8)
    )
    try:
        client.request(
            "POST",
            "/api/v1/device-agents/enroll",
            json.dumps(
                dict(
                    agent_id=state["agent_id"], name=settings.name, proof=state["proof"]
                )
            ),
            {
                "Authorization": "Bearer " + token.read_text().strip(),
                "Content-Type": "application/json",
            },
        )
        response = client.getresponse()
        if response.status != 200:
            raise ValueError("Enrollment rejected")
        payload = json.loads(response.read(4096))
        return complete(settings, state, payload, path, token)
    finally:
        client.close()


def complete(settings, state, payload, path, token):
    settings.websocket(payload["ws_path"])
    if (
        payload["agent_id"] != state["agent_id"]
        or not isinstance(payload["credential"], str)
        or not re.fullmatch(r"[a-f0-9]{64}", payload["credential"])
        or not isinstance(payload["device_id"], str)
        or not re.fullmatch(r"device-[a-f0-9]{20}", payload["device_id"])
    ):
        raise ValueError("Invalid enrollment response")
    state.update(
        origin=settings.origin,
        **{k: payload[k] for k in ("device_id", "credential", "ws_path")},
    )
    save(path, state)
    token.unlink()
    return state


async def verified_enroll(settings, pinned, state, invitation):
    from app.connection import DirectConnection, dial_options
    from app.master_trust import PATH, https_origin, verify_channel
    endpoint = https_origin(settings.origin)
    async with DirectConnection(
        "wss" + endpoint[5:] + PATH, ssl=settings.tls(), proxy=None,
        open_timeout=8, close_timeout=3, max_size=8192, max_queue=4,
        **dial_options(settings, pinned),
    ) as ws:
        await verify_channel(ws, pinned, endpoint)
        await asyncio.wait_for(ws.send(json.dumps({
            "type": "agent.enroll", "invitation": invitation,
            "body": {"agent_id": state["agent_id"], "name": settings.name, "proof": state["proof"]},
        })), 5)
        return json.loads(await asyncio.wait_for(ws.recv(), 8))

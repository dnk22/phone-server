import http.client
import json
from urllib.parse import urlsplit

from app.identity import identity, save


def enroll(settings):
    path = settings.home / "state/identity.json"
    state = identity(path)
    if state.get("origin", settings.origin) != settings.origin:
        raise ValueError("Master changed; explicit re-enrollment required")
    token = settings.home / "config/enrollment"
    if "credential" in state:
        settings.websocket(state["ws_path"])
        return state
    if token.is_symlink() or token.stat().st_mode & 0o077:
        raise ValueError("Enrollment token must be private")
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
        settings.websocket(payload["ws_path"])
        if payload["agent_id"] != state["agent_id"] or len(payload["credential"]) != 64:
            raise ValueError("Invalid enrollment response")
        state.update(
            origin=settings.origin,
            **{k: payload[k] for k in ("device_id", "credential", "ws_path")},
        )
        save(path, state)
        token.unlink()
        return state
    finally:
        client.close()

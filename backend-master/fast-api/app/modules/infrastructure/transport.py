import asyncio
from datetime import UTC, datetime
from urllib.parse import urlsplit

import httpx
from app.core.observability import trace_headers
from fastapi import HTTPException
from sqlalchemy import select, update
from starlette.websockets import WebSocketDisconnect
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from app.core.config import get_settings
from app.database.session import get_sessionmaker

from .enrollment import digest
from .models import nodes


def internal():
    cfg = get_settings()
    url = cfg.AUTOMATION_SERVICE_URL.rstrip("/")
    if len(cfg.AGENT_INTERNAL_KEY) < 32 or urlsplit(url).hostname not in (
        "localhost",
        "127.0.0.1",
        "::1",
    ):
        raise HTTPException(503, "Agent transport unconfigured")
    return url, {"Authorization": "Bearer " + cfg.AGENT_INTERNAL_KEY}


_http = None


def http_client():
    global _http
    if _http is None:
        _http = httpx.AsyncClient(trust_env=False, limits=httpx.Limits(max_connections=20, max_keepalive_connections=10))
    return _http


async def close_http_client():
    global _http
    if _http is not None:
        await _http.aclose()
        _http = None


async def request(path, body=None, *, timeout=None):
    url, headers = internal()
    try:
        response = await http_client().request(
            "POST" if body is not None else "GET",
            url + "/internal/nodes" + path,
            headers={**headers, **trace_headers()},
            json=body,
            timeout=timeout or (13 if body is not None else 3),
        )
    except httpx.HTTPError:
        raise HTTPException(503, "Automation unavailable") from None
    if response.status_code != 200:
        raise HTTPException(response.status_code, "Agent command unavailable")
    return response.json()


async def relay(ws, *, credential=None, accepted=False):
    raw = "Bearer " + credential if credential is not None else ws.headers.get("authorization", "")
    if not raw.startswith("Bearer ") or len(raw) != 71:
        return await ws.close(code=1008)
    match = nodes.c.credential_digest == digest(raw[7:])
    async with get_sessionmaker()() as db:
        row = (
            await db.execute(
                select(nodes.c.agent_id, nodes.c.device_id, nodes.c.name).where(match)
            )
        ).first()
    if not row:
        return await ws.close(code=1008)
    url, headers = internal()
    try:
        async with connect(
            "ws" + url[4:] + "/internal/nodes/socket",
            additional_headers=headers,
            proxy=None,
            open_timeout=4,
            max_size=65536,
            close_timeout=2,
        ) as upstream:
            import json

            await upstream.send(
                json.dumps(
                    {
                        "agent_id": str(row.agent_id),
                        "device_id": row.device_id,
                        "name": row.name,
                        # Only Core's authenticated ingress observes the peer.
                        "verified_peer": ws.client.host if accepted and ws.client else None,
                        **({"direct_ingress": True} if accepted and getattr(
                            getattr(getattr(ws, "scope", {}).get("app"), "state", None), "direct_agent_ingress", False
                        ) else {}),
                    }
                )
            )
            if not accepted:
                await ws.accept()

            async def inbound():
                while True:
                    message = await ws.receive_text()
                    if len(message.encode()) > 65536:
                        return
                    async with get_sessionmaker()() as db:
                        if not await db.scalar(select(nodes.c.agent_id).where(match)):
                            return
                    await asyncio.wait_for(upstream.send(message), 4)

            async def outbound():
                async for message in upstream:
                    data = json.loads(message)
                    if data["type"] in ("ready.ack", "seen"):
                        async with get_sessionmaker()() as db:
                            result = await db.execute(
                                update(nodes)
                                .where(match)
                                .values(last_seen=datetime.now(UTC))
                            )
                            if not result.rowcount:
                                return
                            await db.commit()
                        if data["type"] == "seen":
                            continue
                    await asyncio.wait_for(ws.send_text(message), 4)

            tasks = [asyncio.create_task(fn()) for fn in (inbound, outbound)]
            try:
                await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
    except (OSError, WebSocketException, WebSocketDisconnect):
        pass
    finally:
        try:
            await ws.close(code=1001)
        except (RuntimeError, OSError):
            pass

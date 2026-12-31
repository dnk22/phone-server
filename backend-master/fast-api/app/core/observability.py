"""Request correlation and redacted timing; not an authorization mechanism."""
from contextvars import ContextVar
import logging
import time
from uuid import UUID, uuid4
from app.database.engine import pool_usage

request_id = ContextVar("request_id", default=None)
logger = logging.getLogger("uvicorn.error").getChild("request")


def trace_headers():
    value = request_id.get()
    return {"X-Request-ID": value} if value else {}


class RequestTrace:
    def __init__(self, app, *, accept_internal=False):
        self.app = app
        self.accept_internal = accept_internal

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        identifier = str(uuid4())
        if self.accept_internal:
            raw = dict(scope.get("headers", [])).get(b"x-request-id", b"")
            if len(raw) == 36:
                try:
                    identifier = str(UUID(raw.decode("ascii")))
                except (ValueError, UnicodeError):
                    pass
        token = request_id.set(identifier)
        started = time.monotonic()
        status = 500

        async def traced(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"x-request-id"]
                headers.append((b"x-request-id", identifier.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, traced)
        finally:
            route = getattr(scope.get("route"), "path", "unmatched")
            logger.info("request_completed request_id=%s route=%s method=%s status=%s duration_ms=%.1f db_pool=%s",
                        identifier, route, scope["method"], status, (time.monotonic() - started) * 1000, pool_usage())
            request_id.reset(token)

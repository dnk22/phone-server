from __future__ import annotations

import asyncio
import logging
import secrets
from datetime import UTC, datetime, timedelta

from app.core.config import Settings
from app.core.errors import ServiceError
from app.domain.streams.models import StreamProfile, StreamSession
from app.integrations.stream_gateway.client import StreamGatewayClient
from app.integrations.stream_producer.client import StreamProducerClient
from app.integrations.targets import TargetClient

logger = logging.getLogger(__name__)
VIEWER_CREDENTIAL_REFRESH_WINDOW = timedelta(seconds=30)


class StreamService:
    def __init__(
        self,
        *,
        targets: TargetClient,
        gateway: StreamGatewayClient,
        producer: StreamProducerClient,
        settings: Settings,
    ) -> None:
        self._targets = targets
        self._gateway = gateway
        self._producer = producer
        self._settings = settings
        self._sessions: dict[str, StreamSession] = {}
        self._active: dict[str, str] = {}
        self._device_locks: dict[str, asyncio.Lock] = {}
        self._acquiring: set[str] = set()

    async def create(
        self,
        device_id: str,
        profile: StreamProfile,
        *,
        allow_control: bool = False,
    ) -> StreamSession:
        lock = self._device_locks.setdefault(device_id, asyncio.Lock())
        async with lock:
            self._acquiring.add(device_id)
            try:
                return await self._create_locked(device_id, profile, allow_control=allow_control)
            finally:
                self._acquiring.discard(device_id)

    async def _create_locked(
        self,
        device_id: str,
        profile: StreamProfile,
        *,
        allow_control: bool,
    ) -> StreamSession:
        await self._discard_finished_session(device_id)
        if device_id in self._active:
            session = self._sessions[self._active[device_id]]
            if session.allow_control != allow_control:
                raise ServiceError(
                    "STREAM_ALREADY_ACTIVE",
                    "Device already has a stream with different control access.",
                    status_code=409,
                )
            else:
                try:
                    await self._gateway.renew_viewer_lease(session.session_id)
                    await self._refresh_viewer_credentials_if_needed(session)
                except ServiceError as exc:
                    if exc.code != "STREAM_SESSION_NOT_FOUND":
                        raise
                    await self._forget_session(session)
                else:
                    logger.info(
                        "Reusing active stream session.",
                        extra={
                            "device_id": device_id,
                            "stream_session_id": session.session_id,
                            "lifecycle_transition": "reused",
                        },
                    )
                    return session

        target = await self._targets.resolve(device_id)
        session_id = f"stream_{secrets.token_urlsafe(12)}"
        ingest_token = secrets.token_urlsafe(32)
        viewer_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(UTC) + timedelta(
            seconds=self._settings.SCREEN_STREAM_VIEWER_TOKEN_TTL_SECONDS
        )
        viewer_url = (
            f"{self._settings.SCREEN_STREAM_GATEWAY_PUBLIC_URL.rstrip('/')}"
            f"/ws/v1/streams/{session_id}/view"
        )
        await self._gateway.create(
            {
                "session_id": session_id,
                "device_id": device_id,
                "profile": profile,
                "idle_timeout_seconds": self._settings.SCREEN_STREAM_IDLE_TIMEOUT_SECONDS,
                "ingest_token": ingest_token,
                "viewer_token": viewer_token,
                "viewer_expires_at": expires_at.isoformat(),
                "allow_control": allow_control,
            }
        )
        session = StreamSession(
            session_id=session_id,
            device_id=device_id,
            transport=target.transport,
            profile=profile,
            status="starting",
            viewer_ws_url=viewer_url,
            viewer_token=viewer_token,
            viewer_expires_at=expires_at,
            allow_control=allow_control,
        )
        self._sessions[session_id] = session
        self._active[device_id] = session_id
        try:
            await self._producer.start(
                {
                    "session_id": session_id,
                    "device_id": device_id,
                    "transport": target.transport,
                    "adb_target": target.adb_target,
                    "physical_id": target.physical_id,
                    "profile": profile,
                    "gateway_url": (
                        f"{self._settings.SCREEN_STREAM_GATEWAY_INTERNAL_URL.rstrip('/').replace('http://', 'ws://', 1)}"
                        f"/ws/v1/streams/{session_id}/ingest"
                    ),
                    "ingest_token": ingest_token,
                }
            )
        except (ServiceError, asyncio.CancelledError):
            await self._cleanup_failed_start(session)
            raise
        logger.info(
            "Master stream session starting.",
            extra={
                "device_id": device_id,
                "stream_session_id": session_id,
                "stream_transport": target.transport,
                "lifecycle_transition": "starting",
            },
        )
        return session

    async def _refresh_viewer_credentials_if_needed(
        self,
        session: StreamSession,
    ) -> None:
        now = datetime.now(UTC)
        if session.viewer_expires_at > now + VIEWER_CREDENTIAL_REFRESH_WINDOW:
            return

        viewer_token = secrets.token_urlsafe(32)
        viewer_expires_at = now + timedelta(
            seconds=self._settings.SCREEN_STREAM_VIEWER_TOKEN_TTL_SECONDS
        )
        await self._gateway.refresh_viewer_credentials(
            session.session_id,
            viewer_token=viewer_token,
            viewer_expires_at=viewer_expires_at.isoformat(),
        )
        session.viewer_token = viewer_token
        session.viewer_expires_at = viewer_expires_at

    async def get(self, device_id: str, session_id: str, *, allow_control: bool) -> StreamSession:
        lock = self._device_locks.setdefault(device_id, asyncio.Lock())
        async with lock:
            session = self._require_session(device_id, session_id)
            if session.allow_control and not allow_control:
                raise ServiceError("STREAM_UNAUTHORIZED", "Control permission is required for this session.", status_code=403)
            try:
                gateway_state = await self._gateway.get(session_id)
            except ServiceError as exc:
                if exc.code == "STREAM_SESSION_NOT_FOUND":
                    await self._forget_session(session)
                raise
            session.status = str(gateway_state.get("state") or session.status)
            return session

    def _require_session(self, device_id: str, session_id: str) -> StreamSession:
        session = self._sessions.get(session_id)
        if session is None or session.device_id != device_id:
            raise ServiceError("STREAM_SESSION_NOT_FOUND", "Stream session was not found.", status_code=404)
        return session

    async def destroy(self, device_id: str, session_id: str) -> None:
        lock = self._device_locks.setdefault(device_id, asyncio.Lock())
        async with lock:
            session = self._require_session(device_id, session_id)
            # Do not lose the coordinator record if gateway cleanup fails.
            await self._forget_session(session)

    async def _discard_finished_session(self, device_id: str) -> None:
        session_id = self._active.get(device_id)
        if session_id is None:
            return
        session = self._sessions[session_id]
        if session.status == "error":
            await self._forget_session(session)
            return
        try:
            state = await self._gateway.get(session_id)
        except ServiceError as exc:
            if exc.code != "STREAM_SESSION_NOT_FOUND":
                raise
            await self._forget_session(session)
            return
        if state.get("state") in {"stopped", "error"}:
            await self._forget_session(session)

    async def _forget_session(self, session: StreamSession) -> None:
        # Keep the reservation if either process cannot confirm cleanup.
        session.status = "error"
        results = await asyncio.gather(self._gateway.destroy(session.session_id),
                                       self._producer.stop(session.session_id),
                                       return_exceptions=True)
        for result in results:
            if isinstance(result, BaseException):
                raise result
        self._remove_session(session)

    def _remove_session(self, session: StreamSession) -> None:
        self._sessions.pop(session.session_id, None)
        if self._active.get(session.device_id) == session.session_id:
            self._active.pop(session.device_id, None)

    async def _cleanup_failed_start(self, session: StreamSession) -> None:
        try:
            await self._forget_session(session)
        except ServiceError:
            logger.warning("Stream cleanup unconfirmed; reservation retained.", extra={"stream_session_id": session.session_id})

    async def status(self) -> dict:
        """Observe both actual processes, not just the Python coordinator."""
        known = list(self._sessions.values())
        gateway, producer = await asyncio.gather(self._gateway.list(), self._producer.status())
        # Fail closed if a process returns an invalid status, particularly for USB relinking.
        try:
            if not isinstance(gateway["sessions"], list) or not isinstance(producer["sessions"], list):
                raise ValueError("invalid session list")
            states = {item["device_id"]: item["state"] for item in gateway["sessions"]}
            busy = set(states) | {item["device_id"] for item in producer["sessions"]} | self._acquiring
            if not all(isinstance(key, str) for key in busy) or not all(isinstance(value, str) for value in states.values()):
                raise ValueError("invalid status")
        except (KeyError, TypeError, ValueError) as exc:
            raise ServiceError("STREAM_SERVICE_UNAVAILABLE", "Stream process status is invalid.", status_code=503) from exc
        # Polling historically pruned idle sessions. Keep doing so without depending
        # on the Automation registry, and never touch a session created during this poll.
        for session in known:
            if session.device_id not in busy:
                lock = self._device_locks[session.device_id]
                if lock.locked():
                    busy.add(session.device_id)
                    continue
                async with lock:
                    if self._active.get(session.device_id) == session.session_id:
                        self._remove_session(session)
        return {"ready": True, "states": states, "busy_ids": sorted(busy | self._acquiring),
                "transports": {s.device_id: s.transport for s in self._sessions.values() if s.device_id in states}}

    async def close(self) -> None:
        await asyncio.gather(*(self._cleanup_failed_start(session) for session in list(self._sessions.values())))

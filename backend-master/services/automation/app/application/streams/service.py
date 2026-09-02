from __future__ import annotations

import asyncio
import logging
import secrets
from datetime import UTC, datetime, timedelta

from app.application.devices.reachability import AdbReachabilityResolver
from app.application.devices.registry import DeviceRegistry
from app.core.config import Settings
from app.core.errors import ServiceError
from app.domain.devices.models import Device
from app.domain.streams.models import StreamProfile, StreamSession
from app.integrations.stream_gateway.client import StreamGatewayClient
from app.integrations.stream_producer.client import StreamProducerClient

logger = logging.getLogger(__name__)
VIEWER_CREDENTIAL_REFRESH_WINDOW = timedelta(seconds=30)


class StreamService:
    def __init__(
        self,
        *,
        devices: DeviceRegistry,
        reachability: AdbReachabilityResolver,
        gateway: StreamGatewayClient,
        producer: StreamProducerClient,
        settings: Settings,
    ) -> None:
        self._devices = devices
        self._reachability = reachability
        self._gateway = gateway
        self._producer = producer
        self._settings = settings
        self._sessions: dict[str, StreamSession] = {}
        self._device_locks: dict[str, asyncio.Lock] = {}

    async def create(
        self,
        device_id: str,
        profile: StreamProfile,
        *,
        allow_control: bool = False,
    ) -> StreamSession:
        lock = self._device_locks.setdefault(device_id, asyncio.Lock())
        async with lock:
            return await self._create_locked(
                device_id,
                profile,
                allow_control=allow_control,
            )

    async def _create_locked(
        self,
        device_id: str,
        profile: StreamProfile,
        *,
        allow_control: bool,
    ) -> StreamSession:
        device = await self._devices.get(device_id)
        await self._discard_finished_session(device_id)
        if device.active_session_id is not None:
            session = self._sessions.get(device.active_session_id)
            if session is None:
                self._reset_device_stream(device)
            elif session.allow_control != allow_control:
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
                            "device_id": device.device_id,
                            "stream_session_id": session.session_id,
                            "lifecycle_transition": "reused",
                        },
                    )
                    return session

        target = await self._reachability.resolve(device)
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
                "device_id": device.device_id,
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
            device_id=device.device_id,
            transport=target.transport,
            profile=profile,
            status="starting",
            viewer_ws_url=viewer_url,
            viewer_token=viewer_token,
            viewer_expires_at=expires_at,
            allow_control=allow_control,
        )
        self._sessions[session_id] = session
        device.active_session_id = session_id
        device.selected_stream_transport = target.transport
        device.stream_state = "starting"
        try:
            await self._producer.start(
                {
                    "session_id": session_id,
                    "device_id": device.device_id,
                    "transport": target.transport,
                    "adb_target": target.adb_target,
                    "profile": profile,
                    "gateway_url": (
                        f"{self._settings.SCREEN_STREAM_GATEWAY_PUBLIC_URL.rstrip('/')}"
                        f"/ws/v1/streams/{session_id}/ingest"
                    ),
                    "ingest_token": ingest_token,
                }
            )
        except ServiceError:
            self._sessions.pop(session_id, None)
            self._reset_device_stream(device)
            await self._gateway.destroy(session_id)
            raise
        logger.info(
            "Master stream session starting.",
            extra={
                "device_id": device.device_id,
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

    async def get(self, device_id: str, session_id: str) -> StreamSession:
        session = self._sessions.get(session_id)
        if session is None or session.device_id != device_id:
            raise ServiceError("STREAM_SESSION_NOT_FOUND", "Stream session was not found.", status_code=404)
        try:
            gateway_state = await self._gateway.get(session_id)
        except ServiceError as exc:
            if exc.code == "STREAM_SESSION_NOT_FOUND":
                await self._forget_session(session)
            raise
        session.status = str(gateway_state.get("state") or session.status)
        device = await self._devices.get(device_id)
        device.stream_state = session.status
        return session

    async def refresh_device_states(self, devices: list[Device]) -> None:
        await asyncio.gather(*(self._refresh_device_state(device) for device in devices))

    async def destroy(self, device_id: str, session_id: str) -> None:
        session = self._sessions.get(session_id)
        if session is None or session.device_id != device_id:
            raise ServiceError("STREAM_SESSION_NOT_FOUND", "Stream session was not found.", status_code=404)
        self._sessions.pop(session_id, None)
        try:
            await self._producer.stop(session_id)
        except ServiceError:
            logger.warning(
                "Producer cleanup failed.",
                extra={"device_id": device_id, "stream_session_id": session_id},
            )
        await self._gateway.destroy(session_id)
        device = await self._devices.get(device_id)
        self._reset_device_stream(device)

    async def _discard_finished_session(self, device_id: str) -> None:
        device = await self._devices.get(device_id)
        if device.active_session_id is None:
            return
        session = self._sessions.get(device.active_session_id)
        if session is None:
            self._reset_device_stream(device)
            return
        try:
            state = await self._gateway.get(session.session_id)
        except ServiceError as exc:
            if exc.code != "STREAM_SESSION_NOT_FOUND":
                raise
            await self._forget_session(session)
            return
        if state.get("state") in {"stopped", "error"}:
            await self._forget_session(session)

    async def _refresh_device_state(self, device: Device) -> None:
        if device.active_session_id is None:
            return
        session = self._sessions.get(device.active_session_id)
        if session is None:
            self._reset_device_stream(device)
            return
        try:
            gateway_state = await self._gateway.get(session.session_id)
        except ServiceError as exc:
            if exc.code == "STREAM_SESSION_NOT_FOUND":
                await self._forget_session(session)
                return
            logger.warning(
                "Could not refresh stream state from Gateway.",
                extra={
                    "device_id": device.device_id,
                    "stream_session_id": session.session_id,
                    "error_code": exc.code,
                },
            )
            return
        state = gateway_state.get("state")
        if isinstance(state, str) and state:
            session.status = state
            device.stream_state = state

    async def _forget_session(self, session: StreamSession) -> None:
        self._sessions.pop(session.session_id, None)
        try:
            await self._producer.stop(session.session_id)
        except ServiceError:
            pass
        try:
            device = await self._devices.get(session.device_id)
        except ServiceError:
            return
        self._reset_device_stream(device)

    @staticmethod
    def _reset_device_stream(device: Device) -> None:
        device.active_session_id = None
        device.selected_stream_transport = None
        device.stream_state = "idle"

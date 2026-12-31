import unittest
from types import SimpleNamespace
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException
from app.integrations.stream.client import StreamServiceClient, StreamStatus, optional_stream_status
from app.modules.automation.router import create_automation_device_stream, overlay_stream
from app.modules.automation.schemas import AutomationStreamCreate
from app.modules.infrastructure.usb_links import bind_usb


@asynccontextmanager
async def reserved(*args, **kwargs):
    yield SimpleNamespace(uncertain=False)


class StreamBoundary(unittest.IsolatedAsyncioTestCase):
    def test_absent_stream_does_not_change_device_presence(self):
        device = SimpleNamespace(device_id="node", connected=True, stream_available=True, capabilities={"screen_stream": True}, stream_state="idle")
        overlay_stream(device, None)
        self.assertTrue(device.connected)
        self.assertFalse(device.stream_available)
        self.assertEqual(device.stream_state, "unavailable")
        self.assertFalse(device.capabilities["screen_stream"])

    async def test_core_uses_stream_client_and_derives_control(self):
        client = SimpleNamespace(status=AsyncMock(), post=AsyncMock(return_value={
            "session_id": "s", "device_id": "node", "status": "starting", "profile": "preview",
            "viewer": {"ws_url": "ws://localhost/view", "token": "stub", "expires_at": "2026-01-01T00:00:00Z", "can_control": False},
        }))
        with patch("app.modules.automation.router.reserve", new=reserved), patch("app.modules.automation.router.no_jobs", new=AsyncMock()):
            await create_automation_device_stream("node", AutomationStreamCreate(), False, client, SimpleNamespace(commit=AsyncMock()))
        client.post.assert_awaited_once_with("/api/v1/devices/node/streams", {"profile": "preview", "allow_control": False})

    async def test_disabled_optional_service_and_busy_link_guard(self):
        with patch("app.integrations.stream.client.get_settings", return_value=SimpleNamespace(
            STREAM_SERVICE_ENABLED=False, STREAM_SERVICE_URL="http://127.0.0.1:8302", STREAM_SERVICE_TOKEN="x"*32,
            STREAM_SERVICE_TIMEOUT_SECONDS=1, APP_ENV="test",
        )):
            client = StreamServiceClient()
            try:
                self.assertIsNone(await optional_stream_status(client))
                with self.assertRaises(AppException) as ctx:
                    await client.post("/api/v1/devices/node/streams", {})
                self.assertEqual(ctx.exception.code, ErrorCode.STREAM_SERVICE_UNAVAILABLE)
            finally:
                await client.close()
        with patch("app.modules.infrastructure.usb_links.reserve", new=reserved), patch("app.modules.infrastructure.usb_links.request", new=AsyncMock(return_value={"raw_ids": {"usb": "usb"}})), patch(
            "app.modules.infrastructure.usb_links.get_settings", return_value=SimpleNamespace(STREAM_SERVICE_ENABLED=True),
        ), patch("app.modules.infrastructure.usb_links.get_stream_client") as get_client:
            get_client.return_value.status = AsyncMock(return_value=StreamStatus(ready=True, states={}, busy_ids=["usb"]))
            with self.assertRaises(HTTPException) as ctx:
                await bind_usb(None, "node", "usb")
            self.assertEqual(ctx.exception.status_code, 409)
            get_client.return_value.status.side_effect = AppException(code=ErrorCode.STREAM_SERVICE_UNAVAILABLE, message="offline", status_code=503)
            with self.assertRaises(HTTPException) as ctx:
                await bind_usb(None, "node", "usb")
            self.assertEqual(ctx.exception.status_code, 503)

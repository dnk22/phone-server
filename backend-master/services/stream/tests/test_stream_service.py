import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx

from app.application.streams.service import StreamService
from app.core.config import Settings, get_settings
from app.core.errors import ServiceError
from app.dependencies import get_container
from app.integrations.targets import Target
from app.main import create_app


class StreamTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.targets = SimpleNamespace(resolve=AsyncMock(return_value=Target(transport="adb_usb", adb_target="fixture", physical_id="fixture")))
        self.gateway = SimpleNamespace(
            create=AsyncMock(), get=AsyncMock(return_value={"state": "streaming"}),
            destroy=AsyncMock(), renew_viewer_lease=AsyncMock(),
            refresh_viewer_credentials=AsyncMock(), list=AsyncMock(return_value={"sessions": []}),
        )
        self.producer = SimpleNamespace(start=AsyncMock(), stop=AsyncMock(), status=AsyncMock(return_value={"sessions": []}))
        self.stream = StreamService(
            targets=self.targets, gateway=self.gateway, producer=self.producer,
            settings=Settings(_env_file=None, SCREEN_STREAM_GATEWAY_PUBLIC_URL="wss://example.test"),
        )

    async def test_same_device_reused_without_resolving_target_again(self):
        first, second = await asyncio.gather(self.stream.create("node", "preview"), self.stream.create("node", "focus"))
        self.assertIs(first, second)
        self.targets.resolve.assert_awaited_once_with("node")
        self.producer.start.assert_awaited_once()
        self.assertTrue(first.viewer_ws_url.startswith("wss://example.test/"))
        self.assertTrue(self.producer.start.call_args.args[0]["gateway_url"].startswith("ws://127.0.0.1:8301/"))
        # Removal from Automation (or service shutdown) must not prevent cleanup.
        self.targets.resolve.side_effect = ServiceError("DEVICE_NOT_FOUND", "offline", status_code=404)
        self.assertIs(await self.stream.get("node", first.session_id, allow_control=False), first)
        await self.stream.destroy("node", first.session_id)
        self.gateway.destroy.assert_awaited_once_with(first.session_id)
        self.producer.stop.assert_awaited_once_with(first.session_id)

    async def test_control_token_not_returned_to_view_only_or_wrong_device(self):
        session = await self.stream.create("node", "preview", allow_control=True)
        for device, allowed, code in [("node", False, 403), ("other", True, 404)]:
            with self.assertRaises(ServiceError) as ctx:
                await self.stream.get(device, session.session_id, allow_control=allowed)
            self.assertEqual(ctx.exception.status_code, code)
        with self.assertRaises(ServiceError) as ctx:
            await self.stream.create("node", "preview", allow_control=False)
        self.assertEqual(ctx.exception.code, "STREAM_ALREADY_ACTIVE")

    async def test_failed_producer_start_cleans_reservation(self):
        self.producer.start.side_effect = ServiceError("STREAM_PRODUCER_UNAVAILABLE", "not running", status_code=503)
        with self.assertRaises(ServiceError):
            await self.stream.create("node", "preview")
        self.producer.stop.assert_awaited_once()
        self.gateway.destroy.assert_awaited_once()
        self.assertFalse(self.stream._active)

    async def test_unconfirmed_cleanup_blocks_reacquisition_until_confirmed(self):
        first = await self.stream.create("node", "preview")
        self.producer.stop.side_effect = ServiceError("STREAM_PRODUCER_UNAVAILABLE", "offline", status_code=503)
        with self.assertRaises(ServiceError):
            await self.stream.destroy("node", first.session_id)
        with self.assertRaises(ServiceError):
            await self.stream.create("node", "focus")
        self.targets.resolve.assert_awaited_once()
        self.assertEqual(self.stream._active["node"], first.session_id)
        self.producer.stop.side_effect = None
        self.targets.resolve.return_value = Target(transport="adb_overlay", adb_target="100.64.0.3:37124", physical_id="fixture")
        replacement = await self.stream.create("node", "focus")
        self.assertNotEqual(first.session_id, replacement.session_id)
        self.assertEqual(replacement.transport, "adb_overlay")
        self.assertEqual(self.producer.start.call_args.args[0]["physical_id"], "fixture")

    async def test_status_includes_pending_target_acquisition(self):
        import asyncio
        entered, release = asyncio.Event(), asyncio.Event()
        async def resolve(device_id):
            entered.set()
            await release.wait()
            raise ServiceError("UNAVAILABLE", "test", status_code=503)
        self.targets.resolve.side_effect = resolve
        task = asyncio.create_task(self.stream.create("node", "preview"))
        await entered.wait()
        self.assertIn("node", (await self.stream.status())["busy_ids"])
        release.set()
        with self.assertRaises(ServiceError):
            await task
        self.assertNotIn("node", (await self.stream.status())["busy_ids"])

    async def test_status_includes_orphans_and_rejects_invalid_process_response(self):
        self.gateway.list.return_value = {"sessions": [{"device_id": "a", "state": "streaming"}]}
        self.producer.status.return_value = {"sessions": [{"device_id": "b"}]}
        self.assertEqual(await self.stream.status(), {"ready": True, "states": {"a": "streaming"}, "busy_ids": ["a", "b"], "transports": {}})
        self.producer.status.return_value = {"sessions": {}}
        with self.assertRaises(ServiceError):
            await self.stream.status()

    async def test_idle_record_pruned_and_internal_auth(self):
        session = await self.stream.create("node", "preview")
        await self.stream.status()
        self.assertNotIn(session.session_id, self.stream._sessions)
        app = create_app()
        app.dependency_overrides[get_container] = lambda: SimpleNamespace(streams=self.stream)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 5000)), base_url="http://test") as client:
            self.assertEqual((await client.get("/health")).status_code, 200)
            self.assertEqual((await client.get("/internal/v1/status")).status_code, 401)
            headers = {"Authorization": "Bearer " + get_settings().STREAM_SERVICE_TOKEN}
            self.assertEqual((await client.get("/internal/v1/status", headers=headers)).status_code, 200)
            response = await client.post("/api/v1/devices/node/streams", headers=headers, json={"adb_target": "untrusted"})
            self.assertEqual(response.status_code, 422)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("192.0.2.1", 5000)), base_url="http://test") as client:
            self.assertEqual((await client.get("/internal/v1/status", headers=headers)).status_code, 401)

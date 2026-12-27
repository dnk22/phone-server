import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx

from app.application.devices.reachability import AdbReachabilityResolver
from app.core.config import get_settings
from app.dependencies import get_container
from app.domain.devices.models import AdbUsbPresence, AgentNetwork, AgentPresence, Device
from app.main import create_app


class StreamBoundary(unittest.IsolatedAsyncioTestCase):
    async def test_private_target_resolution_and_no_session_routes(self):
        dev = Device(device_id="device-test", physical_id="fixture", name="Fixture", adb_usb=AdbUsbPresence("usb-fixture"))
        registry = SimpleNamespace(get=AsyncMock(return_value=dev))
        adb = SimpleNamespace(connect_tcpip=AsyncMock())
        container = SimpleNamespace(devices=registry, reachability=AdbReachabilityResolver(adb))
        app = create_app()
        app.dependency_overrides[get_container] = lambda: container
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 5000)), base_url="http://test") as client:
            path = "/internal/v1/stream-targets/device-test"
            self.assertEqual((await client.post(path)).status_code, 401)
            registry.get.assert_not_awaited()
            headers = {"Authorization": "Bearer " + get_settings().STREAM_SERVICE_TOKEN}
            self.assertEqual((await client.post(path, headers=headers)).json(), {"transport": "adb_usb", "adb_target": "usb-fixture"})
            dev.adb_usb = None
            dev.agent = AgentPresence("agent", "wan", AgentNetwork(lan_ip_candidate="192.168.1.2", adb_tcpip_ready=True, adb_tcpip_port=5555))
            response = await client.post(path, headers=headers)
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json()["error"]["code"], "REMOTE_ADB_TRANSPORT_UNAVAILABLE")
            adb.connect_tcpip.assert_not_awaited()
            dev.agent.link = "lan"
            self.assertEqual((await client.post(path, headers=headers)).json(), {"transport": "adb_tcpip", "adb_target": "192.168.1.2:5555"})
            adb.connect_tcpip.assert_awaited_once_with("192.168.1.2:5555")
            self.assertEqual((await client.post("/api/v1/devices/device-test/streams", json={})).status_code, 404)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("192.0.2.1", 5000)), base_url="http://test") as client:
            self.assertEqual((await client.post(path, headers=headers)).status_code, 401)

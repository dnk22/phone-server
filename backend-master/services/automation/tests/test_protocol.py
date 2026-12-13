import unittest
from datetime import UTC, datetime
from unittest.mock import patch
from uuid import uuid4

from app.application.devices.registry import DeviceRegistry
from app.core.config import get_settings
from app.domain.devices.models import AdbDeviceProbe
from app.integrations.device_agents.connections import live, router
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect


class Protocol(unittest.TestCase):
    def test_handshake_and_replacement(self):
        app = FastAPI()
        app.include_router(router)
        key = uuid4().hex
        settings = get_settings()
        with patch.object(settings, "AGENT_INTERNAL_KEY", key), TestClient(app) as c:
            self.assertEqual(c.get("/internal/nodes").status_code, 401)
            c.headers["Authorization"] = "Bearer " + key
            node = {
                "agent_id": str(uuid4()),
                "device_id": "device-" + "a" * 20,
                "name": "Test",
            }
            cap = dict(
                used_bytes=None, physical_total_bytes=None, usable_total_bytes=None
            )
            service = dict(state="unavailable", enabled=None)
            stamp = datetime.now(UTC).isoformat()
            sample = dict(
                device=dict(
                    model=None,
                    android_version=None,
                    arch="x",
                    version="2",
                    link="lan",
                    capabilities={},
                ),
                network=dict(
                    active_address=None,
                    interfaces={},
                    interface_addresses=[],
                    lan_ip_candidate=None,
                    ssh_port=18022,
                    adb_tcpip_ready=False,
                ),
                health=dict(
                    cpu=dict(usage_percent=None, max_frequency_hz=None),
                    memory=cap,
                    storage=cap,
                    battery=dict(level_percent=None, temperature_c=None, charging=None),
                    uptime_seconds=None,
                    updated_at=stamp,
                ),
                checked_at=stamp,
                services={
                    "sshd": service,
                    "device-agent": service,
                    "supervisor": None,
                    "ssh_listening": False,
                    "boot": False,
                },
            )

            def hello(ws):
                ws.send_json(node)
                return ws.receive_json()

            path = "/internal/nodes/socket"
            for invalid in [
                dict(protocol_version=1),
                dict(session_id=str(uuid4())),
                dict(device_id="fake"),
            ]:
                with c.websocket_connect(path) as ws:
                    msg = hello(ws)
                    self.assertFalse(live)
                    ws.send_json(dict(msg, type="ready", snapshot=sample, **invalid))
                    with self.assertRaises(WebSocketDisconnect):
                        ws.receive_json()
            with c.websocket_connect(path) as old:
                a = hello(old)
                old.send_json(dict(a, type="ready", snapshot=sample))
                self.assertEqual(old.receive_json()["type"], "ready.ack")
                with c.websocket_connect(path) as new:
                    b = hello(new)
                    new.send_json(dict(b, type="ready", snapshot=sample))
                    self.assertEqual(new.receive_json()["type"], "ready.ack")
                    with self.assertRaises(WebSocketDisconnect):
                        old.receive_json()
                    new.send_json(dict(b, type="heartbeat", snapshot=sample))
                    self.assertEqual(new.receive_json()["type"], "seen")
                    self.assertEqual(len(live), 1)
            self.assertFalse(live)


class Registry(unittest.IsolatedAsyncioTestCase):
    async def test_usb_reconciliation(self):
        devices = DeviceRegistry()
        probe = AdbDeviceProbe("usb", "verified", "Phone", None, None, None)
        identity = devices._canonical_device_id(probe.physical_id)
        await devices.attach(
            identity,
            "agent",
            "Phone",
            dict(
                device=dict(
                    model=None, android_version=None, capabilities={}, link="lan"
                ),
                network={},
                health={},
            ),
        )
        await devices.upsert_adb(probe)
        self.assertEqual(len(await devices.list()), 1)
        await devices.remove_adb("usb")
        self.assertEqual((await devices.get(identity)).presence_sources, ["agent"])
        await devices.disconnect_agent(identity)
        self.assertEqual(await devices.list(), [])

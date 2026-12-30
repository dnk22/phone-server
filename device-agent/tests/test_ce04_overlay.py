import json
import tempfile
import unittest
from pathlib import Path
from dataclasses import replace
from app.core.config import Settings
from app.connection_manager import EndpointRotation
from app.connection import dial_options
from app.overlay_route import approved_route

LAN = "https://lan.example.test"
PUBLIC = "https://public.example.test"
OVERLAY = "https://master.test.ts.net:8443"
MASTER = "sha256:"+"a"*64
STATE = {"agent_id": "agent", "device_id": "device-"+"a"*20, "origin": LAN, "credential": "fixture"}


class OverlayRoute(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root/"config").mkdir()
        (self.root/"state").mkdir()
        self.file = self.root/"config/tailscale-route.json"
        self.settings = Settings(LAN, "phone", self.root, 18022, candidates=(PUBLIC,), lan_origins=(LAN,))
        self.profile = {"master_id": MASTER}
        self.record = dict(master_id=MASTER, agent_id=STATE["agent_id"], device_id=STATE["device_id"],
                           origin=OVERLAY, master_ip="100.64.0.1", node_ip="100.64.0.2",
                           tailnet="test.ts.net", master_peer_id="master", node_peer_id="phone")
        self.write(self.record)

    def write(self, data):
        self.file.write_text(json.dumps(data))
        self.file.chmod(0o600)

    def test_priority_and_binding(self):
        rotation = EndpointRotation()
        first = rotation.choose(self.settings, STATE, self.profile)
        self.assertEqual(first.origin, LAN)
        rotation.failed_at(first)
        tail = rotation.choose(self.settings, STATE, self.profile)
        self.assertEqual(tail.route_source, "tailscale")
        self.assertEqual(dial_options(tail, self.profile),
                         {"host":"100.64.0.1", "port":8443, "server_hostname":"master.test.ts.net",
                          "local_addr":("100.64.0.2", 0)})
        rotation.failed_at(tail)
        public = rotation.choose(self.settings, STATE, self.profile)
        self.assertEqual(public.origin, PUBLIC)
        rotation.failed_at(public)
        self.assertEqual(rotation.choose(self.settings, STATE, self.profile).origin, LAN)
        with self.assertRaises(ValueError):
            dial_options(replace(tail, dial_source="8.8.8.8"), self.profile)
        with self.assertRaises(ValueError):
            dial_options(tail, None)

    def test_wrong_profile_and_disabled_fallback(self):
        for value in (dict(agent_id="other"), dict(master_id="other"), dict(master_ip="8.8.8.8"),
                      dict(node_ip="100.64.0.1"), dict(origin="https://evil.example.com"),
                      dict(tailnet="other.ts.net")):
            self.write(self.record | value)
            self.assertIsNone(approved_route(self.settings, STATE, self.profile))
        self.write(self.record)
        self.file.chmod(0o644)
        self.assertIsNone(approved_route(self.settings, STATE, self.profile))
        self.file.chmod(0o600)
        self.assertIsNone(approved_route(self.settings, {k:v for k,v in STATE.items() if k!="credential"}, self.profile))
        self.assertIsNone(approved_route(self.settings, STATE, None))

    def test_no_generic_overlay_fallback(self):
        self.file.unlink()
        config = replace(self.settings, candidates=(OVERLAY, PUBLIC))
        rotation = EndpointRotation()
        first = rotation.choose(config, STATE, self.profile)
        rotation.failed_at(first)
        self.assertEqual(rotation.choose(config, STATE, self.profile).origin, PUBLIC)


class SocketProof(unittest.IsolatedAsyncioTestCase):
    async def test_wrong_socket_address_no_bearer(self):
        from unittest.mock import AsyncMock, MagicMock, patch
        from app.connection import session
        settings = Settings(OVERLAY, "phone", Path("/unused"), 18022, route_source="tailscale",
                            dial_host="100.64.0.1", dial_port=8443, dial_source="100.64.0.2")
        fake = MagicMock()
        fake.__aenter__.return_value.local_address = ("100.64.0.99", 123)
        fake.__aenter__.return_value.remote_address = ("100.64.0.1", 8443)
        with patch("app.connection.DirectConnection", return_value=fake), patch("app.connection.prove", AsyncMock()) as prove:
            with self.assertRaises(ValueError):
                await session(settings, STATE, {}, {"master_id": MASTER})
            prove.assert_not_awaited()

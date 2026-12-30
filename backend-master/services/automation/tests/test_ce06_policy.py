import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.application.devices.network_policy import PolicyCache
from app.application.devices.observations import observations
from app.domain.devices.models import Device, AdbUsbPresence, AgentPresence, AgentNetwork

ID = "device-" + "a" * 20
AGENT = "00000000-0000-0000-0000-000000000001"


class NetworkPolicyTests(unittest.TestCase):
    def setUp(self):
        self.cache = PolicyCache()
        self.cfg = SimpleNamespace(AGENT_INTERNAL_KEY="x"*32, PHONE_LAN_DEVICE_IDS=ID,
                                   PHONE_STREAM_OVERLAY_DEVICE_IDS="")
        self.patch = patch("app.application.devices.network_policy.get_settings", return_value=self.cfg)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def payload(self, **changes):
        return {"enabled": True, "policies": [dict(device_id=ID, agent_id=AGENT, version=1,
                lan_access="deny", wan_stream="allow", valid=True, **{}) | changes]}

    def test_inheritance_and_fail_closed(self):
        self.assertFalse(self.cache.allows(ID, AGENT, "lan"))
        self.cache.accept({"enabled": True, "policies": []})
        self.assertTrue(self.cache.allows(ID, AGENT, "lan"))
        self.cache.accept(self.payload())
        self.assertEqual(self.cache.decision(ID, AGENT, "lan"), (False, "explicit", 1))
        self.assertTrue(self.cache.allows(ID, AGENT, "wan"))
        self.assertFalse(self.cache.allows(ID, "different", "wan"))
        self.cache.observed = time.monotonic()-31
        self.assertFalse(self.cache.allows(ID, AGENT, "wan"))

    def test_regression_and_disable(self):
        self.cache.accept(self.payload(version=2))
        with self.assertRaises(ValueError):
            self.cache.accept(self.payload(version=1))
        with self.assertRaises(ValueError):
            self.cache.accept({"enabled": True, "policies": []})
        self.cache.accept(self.payload(version=2) | {"enabled": False})
        self.assertFalse(self.cache.allows(ID, AGENT, "wan"))

    def test_usb_independent_of_policy_and_presence(self):
        device = Device(ID, "serial", "Phone", adb_usb=AdbUsbPresence("serial"))
        result = observations(device)
        self.assertEqual(result["usb"]["state"], "ready")
        self.assertEqual(result["management"]["state"], "unknown")
        self.assertEqual(result["stream_target"]["transport"], "adb_usb")
        device.adb_usb = None
        device.agent = AgentPresence(AGENT, "wan", AgentNetwork(management_route="configured"))
        result = observations(device, {"checked_at": "2026-12-30T00:00:00Z"})
        self.assertEqual(result["management"]["transport"], "configured_unknown")
        self.assertEqual(result["stream_target"]["state"], "unavailable")

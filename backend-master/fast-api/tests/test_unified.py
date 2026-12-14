import unittest
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.modules.infrastructure.router import compose, measurements


class UnifiedInventory(unittest.TestCase):
    def test_usb_presence_is_independent_of_enrollment(self):
        now = datetime.now(UTC)
        usb = {
            "seen": now.isoformat(),
            "name": "Test",
            "model": None,
            "arch": None,
            "android_version": None,
            "ip": None,
            "resolution": None,
        }
        item = {"usb": usb, "stream": True}
        live = {"items": {"test": item}}
        row = {
            "device_id": "test",
            "name": "Agent",
            "agent_id": uuid4(),
            "revoked_at": now,
            "last_seen": None,
        }
        (node,) = compose([], live)
        self.assertTrue(node.online)
        self.assertIsNone(node.agent_id)
        item["agent"] = {"checked_at": now.isoformat()}
        (node,) = compose([row], live)
        self.assertTrue(node.online)
        self.assertFalse(node.agent_connected)
        usb["seen"] = (now - timedelta(seconds=15)).isoformat()
        self.assertEqual(compose([], live), [])
        self.assertFalse(compose([row], live)[0].online)
        self.assertIsNone(compose([row], None)[0].online)

    def test_atomic_sources_and_zero(self):
        data = {
            "updated_at": datetime.now(UTC).isoformat(),
            "battery": {"level": 0},
            "cpu": {"usage": None},
            "memory": {},
            "storage": {},
            "uptime_seconds": 0,
        }
        adb = dict(data, battery={"level": 50}, cpu={"usage": 1})
        health, sources = measurements({"health": data}, {"health": adb})
        self.assertEqual(health["battery"]["level"], 0)
        self.assertEqual(sources["cpu"].source, "adb")
        self.assertEqual(sources["uptime_seconds"].source, "agent")

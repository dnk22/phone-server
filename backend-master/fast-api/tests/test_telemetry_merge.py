import unittest
from datetime import UTC, datetime, timedelta

from app.modules.infrastructure.router import measurements


def snap(**groups):
    data = {
        "battery": None,
        "memory": None,
        "cpu": None,
        "storage": None,
        "uptime_seconds": None,
        "updated_at": datetime.now(UTC).isoformat(),
    }
    data.update(groups)
    return {"health": data}


class FieldLevelFallback(unittest.TestCase):
    def test_agent_field_kept_adb_fills_only_missing(self):
        agent = snap(
            battery={"level_percent": 0, "temperature_c": None, "charging": True},
            memory={"used_bytes": 100, "available_bytes": None},
        )
        adb = snap(
            battery={"level_percent": 77, "temperature_c": 26.0, "charging": False},
            memory={"used_bytes": 999, "available_bytes": 200},
        )
        health, samples = measurements(agent, adb)
        # Zero is a measurement, not missing; agent charging wins.
        self.assertEqual(health["battery"]["level_percent"], 0)
        self.assertEqual(health["battery"]["temperature_c"], 26.0)
        self.assertTrue(health["battery"]["charging"])
        self.assertEqual(health["memory"]["used_bytes"], 100)
        self.assertEqual(health["memory"]["available_bytes"], 200)
        self.assertEqual(samples["battery"].source, "agent")

    def test_stale_agent_falls_back_wholly(self):
        agent = snap(battery={"level_percent": 50})
        agent["health"]["updated_at"] = (
            datetime.now(UTC) - timedelta(minutes=5)
        ).isoformat()
        adb = snap(battery={"level_percent": 61})
        health, samples = measurements(agent, adb)
        self.assertEqual(health["battery"]["level_percent"], 61)
        self.assertEqual(samples["battery"].source, "adb")

    def test_usb_only(self):
        health, samples = measurements(None, snap(uptime_seconds=42))
        self.assertEqual(health["uptime_seconds"], 42)
        self.assertEqual(samples["uptime_seconds"].source, "adb")

    def test_no_fabrication(self):
        health, samples = measurements(None, None)
        self.assertIsNone(health)
        self.assertEqual(samples, {})
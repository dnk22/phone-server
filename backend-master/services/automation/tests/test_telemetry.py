import unittest
from datetime import UTC, datetime

from pydantic import ValidationError

from app.api.schemas import DeviceHealthResponse
from app.domain.devices.health import health_from_payload
from app.integrations.adb.health import _parse_battery, _parse_memory

BATTERY = """AC powered: true
USB powered: false
Wireless powered: false
status: 4
health: 2
level: 77
scale: 100
voltage: 4079
temperature: 257
Charge counter: 2597726
Max charging current: 976
Max charging voltage: 4079091
technology: Li-poly
"""


class Telemetry(unittest.TestCase):
    def payload(self):
        return {
            "battery": {
                "level_percent": 77, "charging": False, "temperature_c": 25.7,
                "status": "not_charging", "health": "good", "plugged": True,
                "power_sources": ["ac"], "voltage_mv": 4079, "charge_counter_uah": 2597726,
                "max_charging_current_ua": 976, "max_charging_voltage_uv": 4079091,
                "technology": "Li-poly",
            },
            "cpu": {"usage_percent": 12.5, "max_frequency_hz": 2841600000},
            "memory": {"used_bytes": 1751520 * 1024, "usable_total_bytes": 5640832 * 1024,
                       "physical_total_bytes": 6 * 1024**3, "available_bytes": 3889312 * 1024},
            "storage": {"used_bytes": None, "usable_total_bytes": None, "physical_total_bytes": None},
            "uptime_seconds": 10,
            "updated_at": datetime.now(UTC).isoformat(),
        }

    def test_adb_reports_same_charging_and_memory(self):
        battery = _parse_battery(BATTERY)
        self.assertFalse(battery.charging)
        self.assertTrue(battery.plugged)
        self.assertEqual(battery.status, "not_charging")
        self.assertEqual(battery.voltage_mv, 4079)
        self.assertIsNone(_parse_battery("AC powered: true").charging)
        memory = _parse_memory("MemTotal: 5640832 kB\nMemAvailable: 3889312 kB")
        self.assertEqual(memory.used_bytes, 1751520 * 1024)
        self.assertEqual(memory.available_bytes, 3889312 * 1024)

    def test_wire_to_domain_to_response_preserves_fields(self):
        payload = self.payload()
        validated = DeviceHealthResponse.model_validate(payload).model_dump(mode="json")
        health = health_from_payload(validated)
        self.assertIsNotNone(health)
        response = DeviceHealthResponse.from_domain(health).model_dump(mode="json")
        self.assertEqual(response, validated)

    def test_old_agent_and_invalid_new_fields(self):
        payload = self.payload()
        payload["battery"] = dict(level_percent=0, temperature_c=None, charging=None)
        del payload["memory"]["available_bytes"]
        parsed = DeviceHealthResponse.model_validate(payload)
        self.assertIsNone(parsed.battery.plugged)
        self.assertIsNone(parsed.memory.available_bytes)
        for field, value in (("voltage_mv", -1), ("status", "invalid"), ("power_sources", ["invalid"])):
            with self.subTest(field=field):
                bad = self.payload()
                bad["battery"][field] = value
                with self.assertRaises(ValidationError):
                    DeviceHealthResponse.model_validate(bad)

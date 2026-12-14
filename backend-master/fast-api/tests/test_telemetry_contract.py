import unittest
from datetime import UTC, datetime
from uuid import uuid4

from app.modules.automation.schemas import AutomationDeviceHealth


class TelemetryContract(unittest.TestCase):
    def test_expanded_health_response(self):
        battery = {
            "level_percent": 77,
            "temperature_c": 25.7,
            "charging": False,
            "status": "not_charging",
            "health": "good",
            "plugged": True,
            "power_sources": ["ac"],
            "voltage_mv": 4079,
            "charge_counter_uah": 2597726,
            "max_charging_current_ua": 976,
            "max_charging_voltage_uv": 4079091,
            "technology": "Li-poly",
        }
        cap = {
            "used_bytes": 1751520 * 1024,
            "physical_total_bytes": 6 * 1024**3,
            "usable_total_bytes": 5640832 * 1024,
        }
        health = {
            "battery": battery,
            "cpu": {"usage_percent": 0, "max_frequency_hz": None},
            "memory": dict(cap, available_bytes=3889312 * 1024),
            "storage": {
                "used_bytes": None,
                "physical_total_bytes": None,
                "usable_total_bytes": None,
            },
            "uptime_seconds": 0,
            "updated_at": datetime.now(UTC).isoformat(),
        }
        self.assertEqual(
            AutomationDeviceHealth.model_validate(health).model_dump(mode="json")[
                "battery"
            ],
            battery,
        )
        from app.modules.infrastructure.router import Node

        payload = Node(
            device_id="device-" + "a" * 20,
            agent_id=uuid4(),
            agent_connected=True,
            enrollment="enrolled",
            installation="installed",
            usb_seen=None,
            resolution=None,
            stream_available=False,
            samples={},
            diagnostic=None,
            name="Test",
            online=True,
            last_seen=None,
            revoked_at=None,
            stale=False,
            snapshot={
                "checked_at": datetime.now(UTC),
                "device": {},
                "network": {},
                "services": {},
                "health": health,
            },
        )
        self.assertEqual(
            payload.model_dump(mode="json")["snapshot"]["health"]["memory"][
                "available_bytes"
            ],
            3889312 * 1024,
        )
        self.assertEqual(
            payload.model_dump(mode="json")["snapshot"]["health"]["battery"], battery
        )

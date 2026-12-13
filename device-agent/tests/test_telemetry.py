import os
import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from app.core.config import Settings
from app.modules.health import (
    CpuTimes, _collect_battery, _cpu_usage, _parse_battery,
    _parse_memory, _read_cpu_times, _read_memory,
)
from app.modules.root_telemetry import RootTelemetry

BATTERY = """Current Battery Service state:
  AC powered: true
  USB powered: false
  Wireless powered: false
  Dock powered: false
  Max charging current: 976
  Max charging voltage: 4079091
  Charge counter: 2597726
  status: 4
  health: 2
  level: 77
  scale: 100
  voltage: 4079
  temperature: 257
  technology: Li-poly
"""
MEMORY = "MemTotal: 5640832 kB\nMemAvailable: 3889312 kB\n"


class Telemetry(unittest.TestCase):
    def test_k20_native_ram_fixture(self):
        with patch.object(Path, "read_text", return_value=MEMORY):
            memory = _read_memory()
        self.assertEqual(memory["usable_total_bytes"], 5640832 * 1024)
        self.assertEqual(memory["available_bytes"], 3889312 * 1024)
        self.assertEqual(memory["used_bytes"], 1751520 * 1024)
        self.assertAlmostEqual(memory["used_bytes"] / memory["usable_total_bytes"] * 100, 31.05, places=2)

    def test_missing_and_invalid_ram_not_zero(self):
        for data in ("", "MemTotal: 10 kB", "MemTotal: 10 kB\nMemAvailable: 11 kB"):
            self.assertIsNone(_parse_memory(data)["used_bytes"])
        self.assertEqual(_parse_memory("MemTotal: 10 kB\nMemAvailable: 10 kB")["used_bytes"], 0)

    def test_k20_battery_fixture(self):
        battery = _parse_battery(BATTERY)
        self.assertEqual(battery, {
            "level_percent": 77, "temperature_c": 25.7, "charging": False,
            "status": "not_charging", "health": "good", "plugged": True,
            "power_sources": ["ac"], "voltage_mv": 4079, "charge_counter_uah": 2597726,
            "max_charging_current_ua": 976, "max_charging_voltage_uv": 4079091,
            "technology": "Li-poly",
        })

    def test_status_not_inferred_from_power(self):
        for status, charging in [(1, None), (2, True), (3, False), (4, False), (5, False)]:
            self.assertIs(_parse_battery("USB powered: true\nstatus: " + str(status))["charging"], charging)
        self.assertIsNone(_parse_battery("AC powered: true")["charging"])
        self.assertIsNone(_parse_battery("Can't find service: battery")["level_percent"])
        self.assertEqual(_parse_battery("level: 0\nscale: 100")["level_percent"], 0)
        self.assertEqual(_parse_battery("level: 150\nscale: 200")["level_percent"], 75)
        self.assertIsNone(_parse_battery("temperature: 99999")["temperature_c"])

    def test_malformed_reads_remain_unavailable(self):
        self.assertIsNone(_parse_battery("level: 80\nscale: 0")["level_percent"])
        self.assertIsNone(_parse_memory("MemTotal: 10 kB\nMemAvailable: 5 kBytes")["available_bytes"])
        self.assertIsNone(_cpu_usage(CpuTimes(100, 50), CpuTimes(110, 65)))

    def test_root_disabled_and_native_first(self):
        with patch("subprocess.run") as run:
            self.assertIsNone(RootTelemetry().read("cpu"))
            run.assert_not_called()
        root = Mock(enabled=True)
        with patch.object(Path, "read_text", return_value="cpu 10 0 10 80 0 0 0 0"):
            self.assertEqual(_read_cpu_times(root), CpuTimes(100, 80))
        root.read.assert_not_called()

    def test_cpu_and_battery_fallback(self):
        root = Mock(enabled=True)
        root.read.side_effect = lambda source: BATTERY if source == "battery" else "cpu 10 0 10 80 0 0 0 0"
        with patch.object(Path, "read_text", side_effect=PermissionError):
            self.assertEqual(_read_cpu_times(root), CpuTimes(100, 80))
        with patch("shutil.which", return_value="/system/bin/dumpsys"), patch("subprocess.run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, "Can't find service: battery", "")
            self.assertEqual(_collect_battery(root)["status"], "not_charging")
        self.assertEqual(_cpu_usage(CpuTimes(100, 80), CpuTimes(200, 150)), 30)

    def test_root_probe_denial_and_timeout_backoff(self):
        for failure in (subprocess.CompletedProcess([], 1, "", ""), subprocess.TimeoutExpired("su", 3)):
            root = RootTelemetry(True)
            with patch("shutil.which", return_value="/system/bin/su"), patch("subprocess.run") as run:
                if isinstance(failure, Exception):
                    run.side_effect = failure
                else:
                    run.return_value = failure
                self.assertIsNone(root.read("cpu"))
                self.assertIsNone(root.read("battery"))
                self.assertFalse(root.available)
                self.assertEqual(run.call_count, 1)

    def test_root_only_fixed_commands_and_independent_failures(self):
        root = RootTelemetry(True)
        with patch("shutil.which", return_value="/system/bin/su"), patch("subprocess.run") as run:
            run.side_effect = [
                subprocess.CompletedProcess([], 0, "0\n", ""),
                subprocess.CompletedProcess([], 1, "", ""),
                subprocess.CompletedProcess([], 0, "0\n", ""),
                subprocess.CompletedProcess([], 0, "cpu 10 0 10 80", ""),
            ]
            self.assertIsNone(root.read("arbitrary shell"))
            self.assertIsNone(root.read("battery"))
            self.assertEqual(root.read("cpu"), "cpu 10 0 10 80")
            self.assertTrue(root.available)
            self.assertEqual([call.args[0] for call in run.call_args_list], [
                ["/system/bin/su", "-c", "/system/bin/id -u"],
                ["/system/bin/su", "-c", "/system/bin/dumpsys battery"],
                ["/system/bin/su", "-c", "/system/bin/id -u"],
                ["/system/bin/su", "-c", "/system/bin/cat /proc/stat"],
            ])
            self.assertTrue(all(call.kwargs["timeout"] == 3 for call in run.call_args_list))

    def test_settings_opt_in(self):
        with patch.dict(os.environ, {"MASTER_URL": "https://example.org", "AGENT_NAME": "Test"}, clear=True):
            self.assertFalse(Settings.load().root_telemetry)
            os.environ["AGENT_ROOT_TELEMETRY"] = "true"
            self.assertTrue(Settings.load().root_telemetry)

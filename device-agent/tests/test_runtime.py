import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.connection import delay
from app.execution.dispatcher import dispatch
from app.modules.health import CpuTimes, _collect_battery, _cpu_usage, _read_cpu_times
from app.modules.logs import tail


class Runtime(unittest.TestCase):
    def test_cpu(self):
        self.assertIsNone(_cpu_usage(None, CpuTimes(10, 4)))
        self.assertEqual(_cpu_usage(CpuTimes(1, 1), CpuTimes(11, 4)), 70)
        with patch.object(Path, "read_text", side_effect=PermissionError):
            self.assertIsNone(_read_cpu_times())
        with (
            patch("shutil.which", return_value="dumpsys"),
            patch("subprocess.run") as run,
        ):
            run.return_value.stdout = "level: 0\ntemperature: 311\nUSB powered: false\nstatus: 3"
            run.return_value.returncode = 0
            battery = _collect_battery()
            self.assertEqual(battery['level_percent'], 0)
            self.assertEqual(battery['temperature_c'], 31.1)
            self.assertIs(battery['charging'], False)
            self.assertEqual(battery['status'], 'discharging')

    def test_commands(self):
        for name, args in [
            ("shell", {}),
            ("service.restart", {"service": "device-agent"}),
            ("logs.tail", {"service": "../sshd", "lines": 10}),
            ("logs.tail", {"service": "sshd", "lines": 101}),
        ]:
            with self.assertRaises(ValueError):
                dispatch(name, args, None, {})
        self.assertTrue(30 <= delay(500) <= 60)

    def test_logs(self):
        with TemporaryDirectory() as d, patch.dict(os.environ, PREFIX=d):
            file = Path(d) / "var/log/sv/sshd/current"
            file.parent.mkdir(parents=True)
            file.write_text("ok\ntoken=private\n")
            self.assertEqual(tail("sshd", 2)["lines"], ["ok", "[redacted]"])
            file.unlink()
            file.symlink_to("/dev/null")
            with self.assertRaises(ValueError):
                tail("sshd", 1)

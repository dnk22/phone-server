import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.core.config import Settings
from app.identity import identity


class Foundation(unittest.TestCase):
    def test_identity(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "state/id"
            a = identity(p)
            self.assertEqual(a, identity(p))
            self.assertNotEqual(a["agent_id"], identity(p.with_name("b"))["agent_id"])
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            p.write_text("bad")
            with self.assertRaises(ValueError):
                identity(p)

    @patch.dict(os.environ, AGENT_NAME="Node")
    def test_origin(self):
        for bad in [
            "http://host",
            "https://x/y",
            "https://user@x",
            "https://x?token=x",
            "https://x#frag",
        ]:
            os.environ["MASTER_URL"] = bad
            with self.assertRaises(ValueError):
                Settings.load()
        os.environ["MASTER_URL"] = "https://example.org"
        cfg = Settings.load()
        self.assertEqual(
            cfg.websocket("/ws/v1/device-agents"),
            "wss://example.org/ws/v1/device-agents",
        )
        with self.assertRaises(ValueError):
            cfg.websocket("//evil.test/ws")

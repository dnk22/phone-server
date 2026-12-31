import tempfile
import unittest
from pathlib import Path
from dataclasses import replace

from app.connection_manager import EndpointRotation
from app.core.config import Settings


class PreferredRoute(unittest.TestCase):
    def test_sticky_lan_does_not_skip_usb_or_promote_public(self):
        lan, public = "https://lan.example", "https://public.example"
        with tempfile.TemporaryDirectory() as path:
            settings = Settings(lan, "test", Path(path), 18022, candidates=(public,),
                                lan_origins=(lan,))
            profile = {"master_id": "master-fixture"}
            rotation = EndpointRotation()
            rotation.load(settings, profile)
            rotation.ready(lan)
            self.assertEqual(rotation.preferred_before_discovery(settings, {}, profile).origin, lan)
            self.assertEqual(rotation.preferred_before_discovery(replace(settings, usb_reverse_enabled=True), {}, profile).route_source, "usb_reverse")
            rotation.failed_at(lan)
            self.assertIsNone(rotation.preferred_before_discovery(settings, {}, profile))
            rotation.ready(public)
            self.assertIsNone(rotation.preferred_before_discovery(settings, {}, profile))

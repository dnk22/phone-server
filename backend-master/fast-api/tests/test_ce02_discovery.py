import unittest
from types import SimpleNamespace
from unittest.mock import patch
from app.modules.infrastructure import discovery

class MasterDiscovery(unittest.IsolatedAsyncioTestCase):
    async def test_disabled_does_not_start_discovery(self):
        with patch.object(discovery, "get_settings", return_value=SimpleNamespace(AGENT_DISCOVERY_ENABLED=False)), patch.object(discovery, "advertise") as ad:
            async with discovery.lifespan(None):
                ad.assert_not_called()

    def test_advertisement_is_scoped_public_hint(self):
        try:
            import zeroconf
        except ImportError:
            self.skipTest("Optional discovery dependency not installed")
        origin = "https://master.example.test:8443"
        config = SimpleNamespace(AGENT_DISCOVERY_ORIGIN=origin)
        profile = {"master_id": "sha256:"+"a"*64, "public_key": "not-advertised"}
        info = discovery.advertisement(config, "192.168.1.10", profile, {origin})
        self.assertEqual(info.type, discovery.TYPE)
        self.assertEqual(info.parsed_addresses(), ["192.168.1.10"])
        self.assertEqual(set(info.properties), {b"v", b"master_id", b"origin"})
        self.assertNotIn(b"not-advertised", info.properties.values())
        with self.assertRaises(ValueError):
            discovery.advertisement(config, "192.168.1.10", profile, set())

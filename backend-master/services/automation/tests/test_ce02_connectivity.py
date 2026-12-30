import time
import unittest
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace

from app.application.devices.lan import resolve_snapshot
from app.application.devices.reachability import AdbReachabilityResolver
from app.core.errors import ServiceError
from app.domain.devices.models import AgentNetwork, AgentPresence, Device
from app.integrations.provisioning import reverse

ID = "device-" + "a"*20
REC = reverse.Owned("serial123", "7", "serial123", ID)


class Reverse(unittest.TestCase):
    def test_owned_cleanup_and_collision(self):
        with patch.object(reverse, "verified", return_value=True), patch.object(reverse, "mappings", return_value=[(reverse.REMOTE, reverse.LOCAL)]), patch.object(reverse, "command") as cmd:
            with self.assertRaises(reverse.Gate):
                reverse._create(REC)
            cmd.assert_not_called()
            self.assertTrue(reverse.remove(REC))
            cmd.assert_called_once_with(REC, "reverse", "--remove", reverse.REMOTE)
        with patch.object(reverse, "verified", return_value=False), patch.object(reverse, "command") as cmd:
            self.assertFalse(reverse.remove(REC))
            cmd.assert_not_called()

    def test_scope_unavailable_cleanup_own_mapping(self):
        with patch.object(reverse, "verified", return_value=True), patch.object(reverse, "mappings", side_effect=[[], [(reverse.REMOTE, reverse.LOCAL)]]), patch.object(reverse, "Target"), patch.object(reverse, "ingress_ready"), patch.object(reverse, "loopback_only", return_value=False), patch.object(reverse, "command") as cmd, patch.object(reverse, "remove") as remove:
            with self.assertRaises(reverse.Gate):
                reverse._create(REC)
            cmd.assert_called_once_with(REC, "reverse", "--no-rebind", reverse.REMOTE, reverse.LOCAL)
            remove.assert_called_once_with(REC)

    def test_reconcile_opt_in_detach_and_no_foreign_adoption(self):
        manager = reverse.ReverseManager()
        node = SimpleNamespace(device_id=ID, physical_id="serial123", adb_usb=SimpleNamespace(serial="serial123"))
        with patch.object(reverse, "configured_ids", return_value=set()), patch.object(reverse, "create") as create:
            manager._reconcile([node])
            create.assert_not_called()
        with patch.object(reverse, "configured_ids", return_value={ID}), patch.object(reverse, "transport", return_value=REC), patch.object(reverse, "create") as create, patch.object(reverse, "verified", return_value=True), patch.object(reverse, "mappings", return_value=[(reverse.REMOTE, reverse.LOCAL)]), patch.object(reverse, "loopback_only", return_value=True), patch.object(reverse, "remove") as remove:
            manager._reconcile([node])
            manager._reconcile([node])
            create.assert_called_once_with(REC)
            manager._reconcile([])
            remove.assert_called_once_with(REC)
            self.assertEqual(manager.owned, {})

    def test_protected_and_wrong_transport(self):
        with patch.object(reverse, "get_settings", return_value=SimpleNamespace(PROTECTED_DEVICE_SERIALS="serial123", PROTECTED_DEVICE_IDS="", ADB_PATH="adb")), patch.object(reverse, "run") as run:
            with self.assertRaises(reverse.Gate):
                reverse.transport("serial123", "serial123", ID)
            with self.assertRaises(reverse.Gate):
                reverse.transport("different", "serial123", ID)
            run.assert_not_called()


class Lan(unittest.IsolatedAsyncioTestCase):
    def sample(self, address, route="discovery"):
        return {"device": {"link": "lan"}, "network": {"management_route": route,
                "active_address": address, "lan_ip_candidate": address,
                "ssh_port": 18022, "adb_tcpip_ready": True}}

    async def test_fresh_address_scope_and_key(self):
        with patch("app.application.devices.lan.scoped", return_value=True), patch("app.application.devices.lan.verified_ssh", side_effect=[True, False]) as ssh:
            a = await resolve_snapshot(ID, "192.168.1.2", self.sample("192.168.1.2"))
            self.assertEqual(a["network"]["ssh_reachability"], "ready")
            b = await resolve_snapshot(ID, "192.168.1.3", self.sample("192.168.1.3"))
            self.assertEqual(b["network"]["ssh_reachability"], "unavailable")
            self.assertFalse(b["network"]["adb_tcpip_ready"])
            ssh.assert_called_with(ID, "192.168.1.3", 18022)
        with patch("app.application.devices.lan.scoped", return_value=False), patch("app.application.devices.lan.verified_ssh") as ssh:
            c = await resolve_snapshot(ID, "192.168.1.3", self.sample("192.168.1.2"))
            self.assertIsNone(c["network"]["lan_ip_candidate"])
            ssh.assert_not_called()
        c = await resolve_snapshot(ID, "127.0.0.1", self.sample("127.0.0.1", "usb_reverse"))
        self.assertIsNone(c["network"]["lan_ip_candidate"])

    async def test_discovered_adb_rechecks_identity_and_freshness(self):
        network = AgentNetwork(active_address="192.168.1.3", lan_ip_candidate="192.168.1.3",
                               adb_tcpip_ready=True, adb_tcpip_port=5555, management_route="discovery",
                               ssh_reachability="ready", master_observed_peer="192.168.1.3")
        agent = AgentPresence("agent", "lan", network)
        import hashlib
        device = Device(ID, "serial123", "Phone", agent=agent,
                        expected_usb_id="device-"+hashlib.sha256(b"serial123").hexdigest()[:20])
        adb = AsyncMock()
        adb.shell.return_value = "other"
        resolver = AdbReachabilityResolver(adb)
        with patch("app.application.devices.network_policy.policy.decision", return_value=(True, "inherited", 0)), \
             patch("app.application.devices.lan.scoped", return_value="192.168.1.1"), \
             patch("app.application.devices.lan.verified_adb_tls_port", return_value=None), \
             patch("app.application.devices.lan.verified_ssh_at", return_value=True):
            with self.assertRaises(ServiceError):
                await resolver.resolve(device)
            adb.shell.return_value = "serial123"
            self.assertEqual((await resolver.resolve(device)).adb_target, "192.168.1.3:5555")
            agent.observed_at = time.monotonic()-31
            with self.assertRaises(ServiceError):
                await resolver.resolve(device)

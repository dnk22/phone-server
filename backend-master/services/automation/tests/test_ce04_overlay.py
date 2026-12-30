import copy
import hashlib
import json
import tempfile
import time
import unittest
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

from app.application.devices import overlay, lan
from app.domain.devices.models import AgentNetwork, AgentPresence
from app.integrations.device_agents import extensions as ext
from app.integrations.device_agents import tailscale_extension as ts

KEY = "device-" + "a"*20
AGENT = str(uuid4())
POLICY = {"tailnet": "test.ts.net", "master_id": "master", "devices": {
    KEY: {"agent_id": AGENT, "peer_id": "phone"}}}
STATUS = {"BackendState": "Running", "TUN": True, "CurrentTailnet": {"MagicDNSSuffix": "test.ts.net"},
          "Self": {"ID": "master", "Online": True, "DNSName": "master.test.ts.net.", "TailscaleIPs": ["100.64.0.1"]},
          "Peer": {"nodekey:x": {"ID": "phone", "Online": True, "InNetworkMap": True, "ShareeNode": False,
                                 "DNSName": "phone.test.ts.net.", "TailscaleIPs": ["100.64.0.2"]}}}


class Membership(unittest.TestCase):
    def test_actual_native_membership_and_identity(self):
        self.assertEqual(overlay.verified_peer(POLICY, STATUS, KEY, AGENT, "100.64.0.2", "100.64.0.1"),
                         ("100.64.0.2", "100.64.0.1"))
        for key, agent, peer, master in (
            (KEY, str(uuid4()), "100.64.0.2", "100.64.0.1"),
            ("device-"+"b"*20, AGENT, "100.64.0.2", "100.64.0.1"),
            (KEY, AGENT, "100.64.0.99", "100.64.0.1"),
            (KEY, AGENT, "100.64.0.2", "100.64.0.99"),
        ):
            self.assertIsNone(overlay.verified_peer(POLICY, STATUS, key, agent, peer, master))

    def test_outage_wrong_tailnet_and_shared_peer(self):
        for path, value in ((("CurrentTailnet", "MagicDNSSuffix"), "other.ts.net"),
                            (("BackendState",), "Stopped"), (("TUN",), False),
                            (("Self", "ID"), "other"), (("Peer", "nodekey:x", "Online"), False),
                            (("Peer", "nodekey:x", "ShareeNode"), True),
                            (("Peer", "nodekey:x", "InNetworkMap"), False)):
            data = copy.deepcopy(STATUS)
            current = data
            for key in path[:-1]:
                current = current[key]
            current[path[-1]] = value
            self.assertIsNone(overlay.verified_peer(POLICY, data, KEY, AGENT))
        with patch.object(overlay, "binding_config", return_value=POLICY), patch.object(overlay, "native_status", side_effect=OSError):
            self.assertIsNone(overlay.authorized_peer(KEY, AGENT))

    def test_private_policy_denies_ambiguous_mapping(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory)/"policy.json"
            file.write_text(json.dumps(POLICY))
            with patch.object(overlay, "get_settings", return_value=SimpleNamespace(PHONE_TAILSCALE_POLICY_PATH=str(file))):
                file.chmod(0o644)
                with self.assertRaises(ValueError):
                    overlay.binding_config()
                file.chmod(0o600)
                self.assertEqual(overlay.binding_config(), POLICY)
                ambiguous = copy.deepcopy(POLICY)
                ambiguous["devices"]["device-"+"b"*20] = POLICY["devices"][KEY]
                file.write_text(json.dumps(ambiguous))
                with self.assertRaises(ValueError):
                    overlay.binding_config()


class OverlayReachability(unittest.IsolatedAsyncioTestCase):
    def sample(self):
        return {"device": {"link": "lan"}, "network": {"management_route": "tailscale",
                "management_local": "100.64.0.2", "management_peer": "100.64.0.1",
                "lan_ip_candidate": "192.168.1.2", "adb_tcpip_ready": True, "ssh_port": 18022}}

    async def test_direct_observed_peer_and_host_key_separate(self):
        with patch.object(overlay, "authorized_peer", return_value=("100.64.0.2", "100.64.0.1")) as peer, patch.object(lan, "verified_ssh_at", side_effect=[False, True]) as ssh:
            public = await lan.resolve_snapshot(KEY, "100.64.0.2", self.sample(), AGENT)
            self.assertFalse(public["network"]["overlay_verified"])
            peer.assert_not_called()
            mismatch = await lan.resolve_snapshot(KEY, "100.64.0.99", self.sample(), AGENT, True)
            self.assertFalse(mismatch["network"]["overlay_verified"])
            ssh.assert_not_called()
            first = await lan.resolve_snapshot(KEY, "100.64.0.2", self.sample(), AGENT, True)
            self.assertTrue(first["network"]["overlay_verified"])
            self.assertEqual(first["network"]["ssh_reachability"], "unavailable")
            second = await lan.resolve_snapshot(KEY, "100.64.0.2", self.sample(), AGENT, True)
            self.assertEqual(second["network"]["ssh_reachability"], "ready")
            self.assertEqual(second["device"]["link"], "wan")
            self.assertFalse(second["network"]["adb_tcpip_ready"])
            self.assertIsNone(second["network"]["lan_ip_candidate"])
            ssh.assert_called_with(KEY, "100.64.0.2", "100.64.0.1")


class Assisted(unittest.TestCase):
    def setUp(self):
        self.adapter = ts.TailscaleAdapter()
        self.usb = Mock()
        self.target = ext.BoundTarget(KEY, "usb", "a"*64, self.usb, AGENT)
        self.request = ext.Request(device_id=KEY, extension_id="tailscale", release=self.adapter.release,
                                   operation="setup", phase="inspect")

    def test_reviewed_manifest_matches_real_artifacts(self):
        self.assertTrue(ext.verify_artifacts(self.request, self.adapter))

    def test_install_consent_and_status(self):
        with patch.object(ts, "package_state", side_effect=[(False, None, True), (True, "1.2.3", True), (True, "1.2.3", True)]), patch.object(ts, "live_overlay", side_effect=[False, False, True]):
            self.assertEqual(self.adapter.inspect(self.request, self.target).manual_step, "install")
            self.assertEqual(self.adapter.inspect(self.request, self.target).manual_step, "bind")
            self.assertTrue(self.adapter.inspect(self.request, self.target).desired)
        with patch.object(ts, "live_overlay", return_value=True):
            report = self.adapter.inspect(self.request.model_copy(update={"operation": "status"}), ext.BoundTarget(KEY, "agent", "a"*64, None, AGENT))
            self.assertIsNone(report.observation.installed)
            self.assertEqual(report.observation.readiness, "ready")

    def test_update_and_removal_recovery_gate(self):
        update = self.request.model_copy(update={"operation": "update", "baseline_version": "1.2.3"})
        with patch.object(ts, "package_state", return_value=(True, "1.2.4", True)), patch.object(ts, "live_overlay", return_value=True), patch.object(ts, "recovery", side_effect=[False, True, True]):
            self.assertEqual(self.adapter.inspect(update, self.target).manual_step, "recovery")
            self.assertTrue(self.adapter.inspect(update, self.target).desired)
            removal = self.adapter.inspect(update.model_copy(update={"operation": "uninstall"}), self.target)
            self.assertEqual(removal.manual_step, "remove")
        with patch.object(ts, "package_state", return_value=(False, None, True)), patch.object(ts, "live_overlay", return_value=False):
            self.assertTrue(self.adapter.inspect(update.model_copy(update={"operation": "uninstall"}), self.target).desired)
        self.assertFalse(ts.newer("1.2.2", "1.2.3"))
        self.assertFalse(ts.newer("1.2.3", "1.2.3"))

    def test_stale_provider_and_config_rejection(self):
        self.target = ext.BoundTarget(KEY, "agent", "a"*64, None, AGENT,
              AgentPresence(AGENT, "wan", AgentNetwork(management_route="tailscale", overlay_verified=True,
                            master_observed_peer="100.64.0.2"), observed_at=time.monotonic()-31))
        with patch.object(ts, "authorized_peer") as peer:
            self.assertFalse(ts.live_overlay(self.target))
            peer.assert_not_called()
        with self.assertRaises(ValueError):
            self.adapter.validate(self.request.model_copy(update={"config": {"key": "secret"}}), self.target)
        self.assertEqual(self.adapter.inspect(self.request, self.target).code, "unsupported")

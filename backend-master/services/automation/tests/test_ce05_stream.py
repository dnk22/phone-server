import hashlib
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.application.devices.reachability import AdbReachabilityResolver
from app.application.devices.registry import DeviceRegistry
from app.core.errors import ServiceError
from app.domain.devices.models import AgentNetwork, AgentPresence, AdbUsbPresence, Device
from app.integrations.adb.client import AdbClient, AdbDeviceState
from app.integrations.device_agents import extensions
from app.integrations.device_agents.extension_types import BoundTarget, Request

ID = "device-" + "1"*20
RAW = "device-" + hashlib.sha256(b"serial123").hexdigest()[:20]
PEER = "100.64.0.3"
MASTER = "100.64.0.2"


class VerifiedStream(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.adb = SimpleNamespace(
            devices=AsyncMock(return_value=[AdbDeviceState("serial123", "device", True)]),
            connect_tcpip=AsyncMock(), shell=AsyncMock(side_effect=lambda _, __, name:
                    "serial123" if name == "ro.serialno" else "37123"))
        self.resolver = AdbReachabilityResolver(self.adb)
        self.device = Device(ID, "", "Phone", expected_usb_id=RAW,
            agent=AgentPresence("agent", "wan", AgentNetwork(management_route="tailscale",
                ssh_reachability="ready", overlay_verified=True, overlay_master_ip=MASTER,
                master_observed_peer=PEER)))
        self.settings = SimpleNamespace(PHONE_STREAM_OVERLAY_DEVICE_IDS=ID, PHONE_LAN_DEVICE_IDS="")
        for name, value in (
            ("get_settings", self.settings),
            ("overlay.authorized_peer", (PEER, MASTER)),
            ("lan.verified_adb_tls_port", 37123),
        ):
            p = patch("app.application.devices.reachability."+name, return_value=value)
            setattr(self, name.split(".")[-1], p.start())
            self.addCleanup(p.stop)
        p = patch("app.application.devices.network_policy.get_settings", return_value=self.settings)
        p.start()
        self.addCleanup(p.stop)

    async def test_overlay_requires_real_identity_and_current_policy(self):
        self.assertFalse(self.device.stream_available)
        target = await self.resolver.resolve(self.device)
        self.assertEqual((target.transport, target.adb_target, target.physical_id), ("adb_overlay", PEER+":37123", "serial123"))
        self.assertTrue(self.device.stream_available)
        self.authorized_peer.return_value = None
        with self.assertRaises(ServiceError):
            await self.resolver.resolve(self.device)
        self.assertFalse(self.device.stream_available)
        self.adb.connect_tcpip.assert_awaited_once()

    async def test_overlay_without_tls_or_opt_in_never_connects(self):
        self.verified_adb_tls_port.return_value = None
        self.device.agent.network.adb_tcpip_ready = True
        self.device.agent.network.adb_tcpip_port = 5555
        with self.assertRaises(ServiceError):
            await self.resolver.resolve(self.device)
        self.settings.PHONE_STREAM_OVERLAY_DEVICE_IDS = ""
        self.verified_adb_tls_port.return_value = 37123
        with self.assertRaises(ServiceError):
            await self.resolver.resolve(self.device)
        self.adb.connect_tcpip.assert_not_awaited()

    async def test_wrong_identity_or_dynamic_port_change(self):
        self.adb.shell.side_effect = ["other"]
        with self.assertRaises(ServiceError):
            await self.resolver.resolve(self.device)
        self.adb.shell.side_effect = ["serial123", "37124"]
        with self.assertRaises(ServiceError):
            await self.resolver.resolve(self.device)
        self.assertFalse(self.device.stream_available)
        self.verified_adb_tls_port.return_value = 37124
        self.adb.shell.side_effect = ["serial123", "37124"]
        self.assertEqual((await self.resolver.resolve(self.device)).adb_target, PEER+":37124")
        self.device.agent.network.master_observed_peer = "100.64.0.4"
        self.assertFalse(self.device.stream_available)

    async def test_stale_and_rebound_after_connect(self):
        async def change(*_):
            self.device.agent.network.master_observed_peer = "100.64.0.5"
        self.adb.connect_tcpip.side_effect = change
        # real native status would deny this binding; post-check also sees changed route.
        with self.assertRaises(ServiceError):
            await self.resolver.resolve(self.device)
        self.assertFalse(self.device.stream_available)
        self.device.agent.observed_at = time.monotonic() - 31
        with self.assertRaises(ServiceError):
            await self.resolver.resolve(self.device)

    async def test_lan_tls_requires_verified_route_and_source(self):
        self.settings.PHONE_LAN_DEVICE_IDS = ID
        self.device.agent.link = "lan"
        n = self.device.agent.network
        n.management_route = "discovery"
        n.master_observed_peer = n.active_address = n.lan_ip_candidate = "192.168.1.3"
        with patch("app.application.devices.lan.scoped", return_value=False):
            with self.assertRaises(ServiceError):
                await self.resolver.resolve(self.device)
            self.adb.connect_tcpip.assert_not_awaited()
        with patch("app.application.devices.lan.scoped", return_value="192.168.1.1"):
            result = await self.resolver.resolve(self.device)
            self.assertEqual((result.transport, result.adb_target), ("adb_tcpip", "192.168.1.3:37123"))
            self.assertTrue(self.device.stream_available)

    async def test_usb_only_and_mDNS_not_usb(self):
        dev = Device(ID, "serial123", "USB", adb_usb=AdbUsbPresence("serial123"))
        self.assertEqual((await self.resolver.resolve(dev)).transport, "adb_usb")
        self.adb.devices.return_value = [AdbDeviceState("serial123", "device", False)]
        with self.assertRaises(ServiceError):
            await self.resolver.resolve(dev)
        self.adb.connect_tcpip.assert_not_awaited()

    async def test_legacy_telemetry_and_missing_association_denied(self):
        self.settings.PHONE_LAN_DEVICE_IDS = ID
        self.device.agent.link = "lan"
        self.device.agent.network.management_route = None
        with self.assertRaises(ServiceError):
            await self.resolver.resolve(self.device)
        self.device.expected_usb_id = None
        with self.assertRaises(ServiceError):
            await self.resolver.resolve(self.device)
        self.adb.connect_tcpip.assert_not_awaited()

    async def test_persisted_usb_hash_survives_cold_start_and_revocation(self):
        registry = DeviceRegistry()
        await registry.configure_usb_aliases({RAW: ID})
        await registry.attach(ID, "agent", "Phone", {
            "device": {"model": None, "android_version": None, "link": "wan", "capabilities": {}},
            "network": {"management_route": "tailscale", "master_observed_peer": PEER,
                        "ssh_reachability": "ready", "overlay_verified": True, "overlay_master_ip": MASTER},
            "health": {}})
        dev = await registry.get(ID)
        self.assertEqual(dev.expected_usb_id, RAW)
        self.assertEqual(dev.physical_id, "")
        self.assertEqual((await self.resolver.resolve(dev)).physical_id, "serial123")
        await registry.invalidate_usb_associations()
        self.assertFalse(dev.stream_available)

    async def test_adb_list_requires_usb_marker(self):
        client = AdbClient("fixture", 1)
        client._run = AsyncMock(return_value="List of devices attached\nserial123 device usb:1-2 transport_id:1\nadb-serial._adb-tls-connect._tcp device transport_id:2\n")
        states = await client.devices()
        self.assertEqual([s.is_usb for s in states], [True, False])


class PortObservation(unittest.TestCase):
    def test_tls_port_parser_fails_closed(self):
        from app.application.devices.lan import verified_adb_tls_port
        with patch("app.application.devices.lan._verified_ssh_command") as command:
            for data in [b"5555", b"18022", b"0", b"65536", b"37123\n22222", b"invalid"]:
                command.return_value = SimpleNamespace(returncode=0, stdout=data)
                self.assertIsNone(verified_adb_tls_port(ID, PEER, MASTER))
            command.return_value = SimpleNamespace(returncode=0, stdout=b"37123\n")
            self.assertEqual(verified_adb_tls_port(ID, PEER, MASTER), 37123)
            command.return_value = SimpleNamespace(returncode=1, stdout=b"37123")
            self.assertIsNone(verified_adb_tls_port(ID, PEER, MASTER))


class SetupOnly(unittest.TestCase):
    def test_pinned_manifest_and_read_only_status(self):
        adapter = extensions.ADAPTERS["stream"]
        body = Request(device_id=ID, extension_id="stream", release=adapter.release,
                       operation="setup", phase="inspect")
        self.assertTrue(extensions.verify_artifacts(body, adapter))
        device = Device(ID, "", "Phone")
        target = BoundTarget(ID, "agent", "a"*64, None, "agent", device=device)
        result = adapter.inspect(body, target)
        self.assertEqual(result.code, "waiting_for_user")
        self.assertIsNone(result.observation.installed)
        self.assertIsNone(result.observation.running)
        usb = BoundTarget(ID, "usb", "a"*64, object(), None)
        result = adapter.inspect(body, usb)
        self.assertTrue(result.desired)
        self.assertEqual(result.observation.readiness, "ready")

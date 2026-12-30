import asyncio
import base64
from dataclasses import replace
import hashlib
import ipaddress
import json
from pathlib import Path
import ssl
import subprocess
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from websockets.asyncio.server import serve
from app.connection_manager import EndpointRotation
from app.core.config import Settings
from app.discovery import Hint, hints, discover
from app.enrollment import enroll, verified_enroll
from app.identity import save
from app.master_trust import NAMESPACE, PATH, approved_bootstrap, read_profile

ORIGIN = "https://master.example.test:8443"
ID = "sha256:" + "a" * 64
LOCAL = ipaddress.IPv4Interface("192.168.1.20/24")


class Discovery(unittest.IsolatedAsyncioTestCase):
    def test_hints_validate_scope_and_ttl(self):
        info = SimpleNamespace(properties={b"v": b"1", b"master_id": ID.encode(), b"origin": ORIGIN.encode()},
                               port=8443, host_ttl=30, other_ttl=30,
                               addresses=[ipaddress.IPv4Address(x).packed for x in
                                          ("192.168.1.70", "192.168.1.70", "192.168.2.70", "127.0.0.1",
                                           "192.168.1.255", "8.8.8.8", "100.64.0.1", "224.0.0.1")])
        result = hints(info, LOCAL, "wlan0", {ORIGIN}, ID, 100, ttl=3)
        self.assertEqual(result, [Hint(ORIGIN, "192.168.1.70", 8443, "wlan0", ID, 103)])
        self.assertEqual(hints(info, LOCAL, "wlan0", {ORIGIN}, ID, 100, ttl=0), [])
        self.assertEqual(hints(info, LOCAL, "wlan0", {ORIGIN}, "sha256:"+"b"*64, 100), [])
        for props in ({b"v": b"2"}, {b"v": b"1", b"origin": b"x"*300, b"master_id": ID.encode()}):
            self.assertEqual(hints(SimpleNamespace(**{**vars(info), "properties": props}), LOCAL,
                                   "wlan0", {ORIGIN}, ID, 100), [])
        info.port = 9999
        self.assertEqual(hints(info, LOCAL, "wlan0", {ORIGIN}, ID, 100), [])

    async def test_optional_unavailable_and_disabled(self):
        settings = Settings(ORIGIN, "node", Path("/unused"), 18022)
        with patch("app.discovery.lan_interface", side_effect=OSError("no multicast")) as iface:
            self.assertEqual(await discover(settings, {"master_id": ID}), ())
            iface.assert_not_called()
            self.assertEqual(await discover(replace(settings, discovery_enabled=True), {"master_id": ID}), ())

    def test_rotate_same_origin_updated_ip_and_usb_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "state").mkdir()
            cfg = Settings(ORIGIN, "node", root, 18022, usb_reverse_enabled=True)
            state, profile = {"origin": ORIGIN}, {"master_id": ID}
            old = Hint(ORIGIN, "192.168.1.70", 8443, "wlan0", ID, time.monotonic()+10)
            new = replace(old, address="192.168.1.71")
            routes = EndpointRotation()
            usb = routes.choose(cfg, state, profile, (old,))
            self.assertEqual((usb.dial_host, usb.dial_port), ("127.0.0.1", 18443))
            routes.failed_at(usb)
            first = routes.choose(cfg, state, profile, (old,))
            self.assertEqual(first.dial_host, old.address)
            routes.failed_at(first)
            self.assertEqual(routes.choose(cfg, state, profile, (new,)).dial_host, new.address)
            self.assertIsNone(routes.choose(replace(cfg, usb_reverse_enabled=False), state, profile,
                                            (replace(new, expires=0),)).dial_host)
            self.assertIsNone(routes.choose(cfg, state, None, (old,)).dial_host)


class Enrollment(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "state").mkdir()
        (self.root / "config").mkdir()
        self.key = self.root / "master"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(self.key)], check=True)
        public = self.key.with_suffix(".pub").read_text().split()
        self.profile = {"version": 1, "public_key": " ".join(public[:2]),
                        "master_id": "sha256:" + hashlib.sha256(base64.b64decode(public[1])).hexdigest()}
        self.state = {"agent_id": "b24518e4-4819-4de5-a41e-3f2769b4f391", "proof": "x"*43}
        save(self.root / "state/identity.json", self.state)
        self.token = self.root / "config/enrollment"
        self.token.write_text("i"*43)
        self.token.chmod(0o600)
        self.settings = Settings(ORIGIN, "fixture", self.root, 18022, discovery_enabled=True)

    def test_discovery_without_approval_never_sends_invite(self):
        with patch("app.enrollment.http.client.HTTPSConnection") as legacy:
            with self.assertRaises(ValueError):
                enroll(self.settings)
            legacy.assert_not_called()
        self.assertTrue(self.token.exists())
        self.assertIsNone(read_profile(self.root / "state/master-trust.json"))

    def test_approved_bootstrap_preserves_pin_and_invite_on_failed_enroll(self):
        save(self.root / "config/master-profile.json", self.profile)
        self.assertEqual(approved_bootstrap(self.settings, self.state), self.profile)
        with patch("app.enrollment.verified_enroll", side_effect=ValueError("unreachable")):
            with self.assertRaises(ValueError):
                enroll(self.settings)
        self.assertTrue(self.token.exists())
        self.assertEqual(read_profile(self.root / "state/master-trust.json", self.state["agent_id"]), self.profile)
        self.assertEqual(json.loads((self.root / "state/identity.json").read_text()), self.state)

    async def test_real_tls_usb_dial_override_keeps_authority(self):
        cert, tls_key = self.root / "cert.pem", self.root / "tls.key"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-keyout", str(tls_key), "-out", str(cert), "-days", "1",
                        "-subj", "/CN=master.example.test", "-addext",
                        "subjectAltName=DNS:master.example.test"], check=True, capture_output=True)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, tls_key)
        received = []
        hosts = []
        sni = []
        context.set_servername_callback(lambda sock, name, ctx: sni.append(name))
        forged = False

        async def handler(ws):
            hosts.append(ws.request.headers["Host"])
            try:
                challenge = json.loads(await ws.recv())
                payload = f"{NAMESPACE}\n{self.profile['master_id']}\n{challenge['origin']}\n{PATH}\n{challenge['nonce']}\n".encode()
                signature = subprocess.run(["ssh-keygen", "-Y", "sign", "-f", str(self.key), "-n", NAMESPACE],
                                           input=payload, capture_output=True, check=True).stdout.decode()
                await ws.send(json.dumps({**self.profile, "type": "master.proof", "origin": challenge["origin"],
                                          "nonce": challenge["nonce"], "signature": "invalid" if forged else signature}))
                request = json.loads(await ws.recv())
                received.append(request)
                await ws.send(json.dumps({"ok": True}))
            except Exception:
                return
        cfg = replace(self.settings, ca=str(cert), dial_host="127.0.0.1", dial_port=18443, route_source="usb_reverse")
        try:
            server = await serve(handler, "127.0.0.1", 18443, ssl=context)
        except OSError:
            self.skipTest("Isolated USB fixture port already in use")
        async with server:
            self.assertEqual(await verified_enroll(cfg, self.profile, self.state, "i"*43), {"ok": True})
            self.assertEqual(hosts, ["master.example.test:8443"])
            self.assertEqual(sni, ["master.example.test"])
            self.assertEqual(received[0]["invitation"], "i"*43)
            forged = True
            with self.assertRaises(ValueError):
                await verified_enroll(cfg, self.profile, self.state, "i"*43)
            with self.assertRaises(ssl.SSLCertVerificationError):
                await verified_enroll(replace(cfg, origin="https://other.example.test:8443"), self.profile, self.state, "i"*43)
            self.assertEqual(len(received), 1)

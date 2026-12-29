import base64
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app.connection_manager import EndpointRotation
from app.core.config import Settings
from app.enrollment import enroll
from app.identity import save
from app.master_trust import NAMESPACE, PATH, persist_trust, prove, trust, verify, validate_profile, https_origin
from app.modules.snapshot import network

A = "https://master-a.example:8443"
B = "https://master-b.example:8443"
CREDENTIAL = "a" * 64


class MasterTrust(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.key = self.root / "master"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(self.key)], check=True)
        public = self.key.with_suffix(".pub").read_text().split()
        self.profile = {
            "version": 1,
            "public_key": " ".join(public[:2]),
            "master_id": "sha256:" + hashlib.sha256(base64.b64decode(public[1])).hexdigest(),
        }
        self.settings = Settings(A, "test", self.root, 18022, candidates=(B,))
        self.state = {"agent_id": "b24518e4-4819-4de5-a41e-3f2769b4f391", "proof": "x" * 43,
                      "device_id": "device-" + "1" * 20, "credential": CREDENTIAL,
                      "origin": A, "ws_path": "/ws/v1/device-agents"}
        (self.root / "state").mkdir(mode=0o700)
        save(self.root / "state/identity.json", self.state)

    def signed(self, endpoint, nonce):
        data = f"{NAMESPACE}\n{self.profile['master_id']}\n{endpoint}\n{PATH}\n{nonce}\n".encode()
        sig = subprocess.run(
            ["ssh-keygen", "-Y", "sign", "-f", str(self.key), "-n", NAMESPACE],
            input=data, capture_output=True, check=True,
        ).stdout.decode()
        return {**self.profile, "type": "master.proof", "origin": endpoint, "nonce": nonce, "signature": sig}

    async def test_same_socket_valid_and_forged_proof(self):
        test = self

        class Socket:
            def __init__(self, forged):
                self.sent = []
                self.forged = forged

            async def send(self, value):
                self.sent.append(json.loads(value))

            async def recv(self):
                challenge = self.sent[0]
                value = test.signed(challenge["origin"], challenge["nonce"])
                if self.forged:
                    value["signature"] = "bad-signature"
                return json.dumps(value)

        good = Socket(False)
        await prove(good, self.profile, B, CREDENTIAL)
        self.assertEqual(good.sent[-1], {"type": "agent.authenticate", "credential": CREDENTIAL})
        bad = Socket(True)
        with self.assertRaises(ValueError):
            await prove(bad, self.profile, B, CREDENTIAL)
        self.assertEqual(len(bad.sent), 1)
        self.assertNotIn(CREDENTIAL, json.dumps(bad.sent))

    def test_nonce_origin_and_key_binding(self):
        nonce = "f" * 64
        proof = self.signed(A, nonce)
        verify(proof, self.profile, A, nonce)
        for endpoint, challenge in [(B, nonce), (A, "1" * 64)]:
            with self.assertRaises(ValueError):
                verify(proof, self.profile, endpoint, challenge)
        for fail in [{**proof, "origin": B}, {**proof, "master_id": "sha256:" + "0" * 64}]:
            with self.assertRaises(ValueError):
                verify(fail, self.profile, B, nonce)
        with self.assertRaises(ValueError):
            validate_profile({**self.profile, "public_key": "ssh-ed25519 AAAA"})

    def test_migration_preserves_original_state_and_rejects_other_installation(self):
        path = self.root / "state/identity.json"
        before = path.read_bytes()
        with patch("app.master_trust.fetch_profile", return_value=self.profile) as fetch:
            self.assertEqual(trust(self.settings, self.state), self.profile)
            self.assertEqual(fetch.call_count, 1)
            self.assertFalse((self.root / "state/master-trust.json").exists())
            persist_trust(self.settings, self.state, self.profile)
            self.assertEqual(trust(replace(self.settings, origin=B), self.state), self.profile)
            self.assertEqual(fetch.call_count, 1)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(enroll(replace(self.settings, origin=B)), self.state)
        self.assertEqual((self.root / "state/master-trust.json").stat().st_mode & 0o777, 0o600)
        with self.assertRaises(ValueError):
            trust(self.settings, dict(self.state, agent_id="different"))
        (self.root / "state/master-trust.json").write_text("broken")
        with self.assertRaises(ValueError):
            trust(self.settings, self.state)

    def test_no_migration_on_untrusted_new_origin_or_profile_error(self):
        with patch("app.master_trust.fetch_profile", side_effect=ValueError("wrong")):
            with self.assertRaises(ValueError):
                trust(self.settings, self.state)
        self.assertFalse((self.root / "state/master-trust.json").exists())
        with patch("app.master_trust.fetch_profile") as fetch:
            with self.assertRaises(ValueError):
                trust(replace(self.settings, origin=B), self.state)
            fetch.assert_not_called()
        with self.assertRaises(ValueError):
            enroll(replace(self.settings, origin=B))

    def test_fallback_and_last_verified_route(self):
        routes = EndpointRotation()
        self.assertEqual(routes.choose(self.settings, self.state, None).origin, A)
        routes.failed_at(A)
        self.assertEqual(routes.choose(self.settings, self.state, self.profile).origin, B)
        routes.ready(B)
        self.assertEqual(EndpointRotation().choose(self.settings, self.state, self.profile).origin, B)
        routes.failed_at(B)
        self.assertEqual(routes.choose(self.settings, self.state, self.profile).origin, A)
        routes.failed_at(A)
        self.assertEqual(routes.choose(self.settings, self.state, self.profile).origin, B)

    def test_socket_source_recomputed_on_ip_change(self):
        with patch("app.modules.snapshot.run", return_value=""), patch.dict(os.environ, ADB_TCPIP_READY="true"):
            self.assertEqual(network(self.settings, "192.168.1.12")["lan_ip_candidate"], "192.168.1.12")
            self.assertEqual(network(self.settings, "192.168.1.22")["active_address"], "192.168.1.22")
            self.assertIsNone(network(self.settings, "100.64.9.1")["lan_ip_candidate"])
            self.assertIsNone(network(self.settings, "::1")["lan_ip_candidate"])

    def test_pinned_reissue_keeps_trust_uses_verified_channel(self):
        persist_trust(self.settings, self.state, self.profile)
        path = self.root / "state/identity.json"
        save(path, {"agent_id": self.state["agent_id"], "proof": self.state["proof"]})
        (self.root/"config").mkdir(mode=0o700)
        token = self.root/"config/enrollment"
        token.write_text("x"*43)
        token.chmod(0o600)
        issued = {k: self.state[k] for k in ("agent_id", "device_id", "ws_path", "credential")}
        with patch("app.enrollment.verified_enroll", return_value=issued) as call:
            restored = enroll(replace(self.settings, origin=B))
            call.assert_awaited_once()
        self.assertEqual(restored["agent_id"], self.state["agent_id"])
        self.assertEqual(restored["device_id"], self.state["device_id"])
        self.assertEqual(trust(replace(self.settings, origin=B), restored), self.profile)
        self.assertFalse(token.exists())

    def test_endpoint_validation(self):
        for endpoint in ["http://localhost", "https://host/path", "https://u@host",
                         "https://host?x=1", "https://host:0", "https://host\\evil"]:
            with self.assertRaises(ValueError):
                https_origin(endpoint)
        self.assertEqual(https_origin("https://Master.example:8443"), "https://master.example:8443")
        self.assertEqual(https_origin("https://Master.example:443"), "https://master.example")

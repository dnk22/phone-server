from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.modules.infrastructure import master_identity as mid
from app.modules.infrastructure.ingress import app

A = "https://master.example:8443"
B = "https://other.example:8443"
NONCE = "f" * 64
CREDENTIAL = "a" * 64


class MasterIdentityTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.root.chmod(0o700)
        self.key = self.root / "master"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(self.key)], check=True)
        self.config = SimpleNamespace(AGENT_MASTER_KEY_PATH=str(self.key), AGENT_MASTER_ORIGINS=A + "," + B)
        p = patch.object(mid, "get_settings", return_value=self.config)
        p.start()
        self.addCleanup(p.stop)
        self.client = TestClient(app, base_url=A)
        self.addCleanup(self.client.close)

    def test_profile_and_proof_key_continuity(self):
        response = self.client.get("/api/v1/device-agents/master-profile")
        self.assertEqual(response.status_code, 200, response.text)
        info = response.json()
        proof = mid.sign(self.key, B, NONCE)
        self.assertEqual(info["master_id"], proof["master_id"])
        self.assertEqual(info["public_key"], proof["public_key"])
        allowed = self.root / "allowed"
        sig = self.root / "signature"
        allowed.write_text("master " + info["public_key"] + "\n")
        sig.write_text(proof["signature"])
        argv = ["ssh-keygen", "-Y", "verify", "-f", str(allowed), "-I", "master", "-n", mid.NAMESPACE, "-s", str(sig)]
        self.assertEqual(subprocess.run(argv, input=mid.message(info["master_id"], B, NONCE), capture_output=True).returncode, 0)
        self.assertNotEqual(subprocess.run(argv, input=mid.message(info["master_id"], A, NONCE), capture_output=True).returncode, 0)

    def test_verified_websocket_then_existing_relay(self):
        async def relay(ws, **kwargs):
            self.assertEqual(kwargs, {"credential": CREDENTIAL, "accepted": True})
            await ws.send_json({"relay": "ok"})
            await ws.close(code=1000)

        with patch("app.modules.infrastructure.ingress.relay", side_effect=relay) as handler:
            with self.client.websocket_connect("wss://master.example:8443" + mid.PATH) as ws:
                ws.send_json({"type": "master.challenge", "origin": A, "nonce": NONCE})
                proof = ws.receive_json()
                self.assertEqual(proof["origin"], A)
                self.assertEqual(proof["nonce"], NONCE)
                handler.assert_not_called()
                ws.send_json({"type": "agent.authenticate", "credential": CREDENTIAL})
                self.assertEqual(ws.receive_json(), {"relay": "ok"})
            handler.assert_awaited_once()

    def test_unconfigured_origin_wrong_challenge_or_early_bearer(self):
        with patch("app.modules.infrastructure.ingress.relay", new_callable=AsyncMock) as handler:
            with self.assertRaises(WebSocketDisconnect):
                with self.client.websocket_connect("wss://evil.example:8443" + mid.PATH):
                    pass
            with self.assertRaises(WebSocketDisconnect):
                with self.client.websocket_connect("wss://master.example:8443" + mid.PATH, headers={"Authorization": "Bearer " + CREDENTIAL}):
                    pass
            with self.client.websocket_connect("wss://master.example:8443" + mid.PATH) as ws:
                ws.send_json({"type": "master.challenge", "origin": B, "nonce": NONCE})
                with self.assertRaises(WebSocketDisconnect):
                    ws.receive_json()
            handler.assert_not_called()

    def test_verified_reissue_delegates_existing_claim(self):
        issued = {"agent_id": UUID("b24518e4-4819-4de5-a41e-3f2769b4f391"),
                  "device_id": "device-"+"1"*20, "credential": CREDENTIAL,
                  "ws_path": "/ws/v1/device-agents"}
        maker = MagicMock()
        db = maker.return_value.return_value.__aenter__.return_value
        with patch("app.modules.infrastructure.ingress.get_sessionmaker", maker), patch(
            "app.modules.infrastructure.ingress.claim", new_callable=AsyncMock, return_value=issued
        ) as claim:
            with self.client.websocket_connect("wss://master.example:8443" + mid.PATH) as ws:
                ws.send_json({"type": "master.challenge", "origin": A, "nonce": NONCE})
                self.assertEqual(ws.receive_json()["type"], "master.proof")
                claim.assert_not_called()
                ws.send_json({"type": "agent.enroll", "invitation": "x"*43,
                              "body": {"agent_id": str(issued["agent_id"]), "name": "node", "proof": "y"*43}})
                self.assertEqual(ws.receive_json()["device_id"], issued["device_id"])
            claim.assert_awaited_once()
            self.assertEqual(claim.await_args.args[:2], (db, "x"*43))

    def test_fail_closed_key_and_legacy_not_enabled(self):
        self.key.chmod(0o644)
        self.assertEqual(self.client.get("/api/v1/device-agents/master-profile").status_code, 503)
        self.config.AGENT_MASTER_KEY_PATH = ""
        self.config.AGENT_MASTER_ORIGINS = ""
        self.assertEqual(self.client.get("/api/v1/device-agents/master-profile").status_code, 404)

    def test_legacy_route_preserved(self):
        async def relay(ws, **kwargs):
            self.assertEqual(kwargs, {})
            await ws.accept()
            await ws.close(code=1000)
        with patch("app.modules.infrastructure.ingress.relay", side_effect=relay) as handler:
            with self.client.websocket_connect("wss://master.example:8443/ws/v1/device-agents", headers={"Authorization": "Bearer " + CREDENTIAL}):
                pass
            handler.assert_awaited_once()

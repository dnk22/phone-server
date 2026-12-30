import hashlib
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

from app.integrations.device_agents import extensions as ext


class ExecutorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        directory = root/"deploy"/"extensions"/"fixture"
        directory.mkdir(parents=True)
        (directory/"manifest.json").write_bytes(b"reviewed")
        (directory/"fixture.bin").write_bytes(b"artifact")
        self.artifact = directory/"fixture.bin"
        self.adapter = Mock(release=hashlib.sha256(b"reviewed").hexdigest(), target_modes={"agent"},
                            operations={"setup", "uninstall"}, affects_connectivity=True,
                            artifacts=(("fixture.bin", hashlib.sha256(b"artifact").hexdigest()),))
        self.adapter.inspect.side_effect = lambda *_: ext.Result(
            code="ready", observation=ext.Observation(installed=False, observed_at=datetime.now(UTC)))
        self.adapter.apply.return_value = ext.Result(code="ready")
        self.agent = uuid4()
        self.device = SimpleNamespace(physical_id="serial123", adb_usb=None,
                                      agent=SimpleNamespace(agent_id=str(self.agent), fresh=lambda: True))
        self.body = ext.Request(device_id="device-"+"1"*20, extension_id="fixture",
                                release=self.adapter.release, expected_agent=self.agent,
                                operation="setup", phase="inspect")
        for target, value in (("ROOT", root), ("CACHE", root/"cache")):
            p = patch.object(ext, target, value)
            p.start()
            self.addCleanup(p.stop)
        self.settings = patch.object(ext, "get_settings", return_value=SimpleNamespace(
            PROTECTED_DEVICE_IDS="", PROTECTED_DEVICE_SERIALS=""))
        self.settings.start()
        self.addCleanup(self.settings.stop)

    def perform(self, body=None):
        return ext.perform(body or self.body, self.adapter, self.device)

    def test_digest_and_no_mutation(self):
        self.artifact.write_bytes(b"changed")
        self.assertEqual(self.perform().code, "artifact_mismatch")
        self.adapter.inspect.assert_not_called()
        self.adapter.apply.assert_not_called()

    def test_target_and_offline(self):
        self.assertEqual(self.perform(self.body.model_copy(update={"expected_agent": uuid4()})).code, "target_changed")
        self.device.agent = None
        self.assertEqual(self.perform().code, "offline")
        self.adapter.apply.assert_not_called()

    def test_duplicate_delivery_and_proof(self):
        binding = self.perform().binding
        apply = self.body.model_copy(update=dict(phase="apply", binding=binding, job_id=uuid4()))
        self.assertEqual(self.perform(apply).code, "ready")
        self.assertEqual(self.perform(apply).code, "recovery_required")
        self.adapter.apply.assert_called_once()
        self.adapter.inspect.side_effect = lambda *_: ext.Result(
            code="ready", observation=ext.Observation(installed=True, observed_at=datetime.now(UTC)), desired=True)
        self.assertTrue(self.perform(apply).desired)
        self.adapter.apply.assert_called_once()

    def test_risky_and_protected(self):
        binding = self.perform().binding
        apply = self.body.model_copy(update=dict(phase="apply", binding=binding, job_id=uuid4(), operation="uninstall"))
        self.assertEqual(self.perform(apply).code, "recovery_required")
        self.settings.stop()
        with patch.object(ext, "get_settings", return_value=SimpleNamespace(
            PROTECTED_DEVICE_IDS=self.body.device_id, PROTECTED_DEVICE_SERIALS="")):
            self.assertEqual(self.perform().code, "target_changed")
        self.adapter.apply.assert_not_called()

    def test_shared_lock(self):
        import fcntl
        ext.CACHE.mkdir()
        with (ext.CACHE/(self.body.device_id+".lock")).open("a") as file:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self.perform().code, "busy")
        self.adapter.apply.assert_not_called()


class NoProductionFixtures(unittest.IsolatedAsyncioTestCase):
    async def test_unknown_adapter(self):
        self.assertEqual(set(ext.ADAPTERS), {"tailscale", "stream"})
        body = ext.Request(device_id="device-"+"1"*20, extension_id="fixture",
                           release="a"*64, operation="status", phase="inspect")
        self.assertEqual((await ext.execute(body)).code, "unsupported")

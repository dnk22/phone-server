import hashlib
import json
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError

from app.modules.infrastructure import extension_catalog as cat, extensions as ext
from app.modules.infrastructure.extension_protocol import ExecutorResult, Observation, validated_result

MANIFEST = dict(id="fixture", version="1.0.0", title="Fixture", kind="setup-only",
                platforms=["android-termux"], target_modes=["usb", "agent"],
                capabilities=["test"], operations=["setup", "configure", "uninstall", "rollback"],
                config={"enabled": {"kind": "boolean", "required": True}},
                affects_connectivity=True, manual_steps={"consent": "Approve on the device"})


def item():
    return cat.CatalogItem(manifest=cat.Manifest.model_validate(MANIFEST), release="a"*64)


def result(**kwargs):
    return ExecutorResult(code=kwargs.pop("code", "ready"), binding="b"*64,
                          observation=Observation(installed=True, version="1.0.0", observed_at=datetime.now(UTC)), **kwargs)


class CatalogTests(unittest.TestCase):
    def test_closed_catalog_and_digest(self):
        self.assertEqual([i.manifest.id for i in cat.catalog()], ["stream", "tailscale"])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/"fixture").mkdir()
            file = root/"fixture"/"manifest.json"
            file.write_text(json.dumps(MANIFEST))
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
            with patch.object(cat, "ROOT", root), patch.object(cat, "REVIEWED", {"fixture": digest}):
                self.assertEqual(cat.catalog()[0].release, digest)
                with self.assertRaises(KeyError):
                    cat.catalog_item("../fixture")
                file.write_text("{}")
                with self.assertRaises(ValueError):
                    cat.catalog_item("fixture")

    def test_config_and_lifecycle(self):
        manifest = item().manifest
        manifest.validate_config({"enabled": True}, "setup")
        for config in ({"enabled": 1}, {"enabled": "true"}, {"script": "anything"}, {}):
            with self.assertRaises(ValueError):
                manifest.validate_config(config, "setup")
        with self.assertRaises(ValidationError):
            cat.Manifest.model_validate(dict(MANIFEST, operations=["start"]))
        with self.assertRaises(ValidationError):
            cat.Artifact(filename="../evil", sha256="a"*64, provenance="repo-reviewed", source="repo")

    def test_status_freshness_and_manual_instruction(self):
        stale = result(desired=True, safe_to_retry=True, independent_recovery=True)
        stale.observation.observed_at = datetime.now(UTC)-timedelta(minutes=2)
        stale = validated_result(stale.model_dump(mode="json"), item().manifest)
        self.assertIsNone(stale.observation.installed)
        self.assertFalse(stale.desired or stale.safe_to_retry or stale.independent_recovery)
        for bad in (result(manual_step="unexpected"), result()):
            if bad.manual_step is None:
                bad.observation.running = True
            with self.assertRaises(ValueError):
                validated_result(bad.model_dump(mode="json"), item().manifest)


class JobGates(unittest.TestCase):
    def job(self, operation="setup", attempted=False):
        return {"binding": "b"*64, "context": {"action": operation, "attempted": attempted}}

    def test_unknown_never_replay(self):
        job = self.job(attempted=True)
        self.assertEqual(ext.gate(job, item(), result())[0], "recovery")
        self.assertIsNone(ext.gate(job, item(), result(safe_to_retry=True)))
        self.assertEqual(ext.gate(job, item(), result(desired=True))[0], "completed")
        self.assertEqual(ext.gate(job, item(), ExecutorResult(code="outcome_unknown"))[0], "recovery")

    def test_recovery_and_manual_gate(self):
        job = self.job("uninstall")
        self.assertEqual(ext.gate(job, item(), result())[0], "recovery")
        self.assertIsNone(ext.gate(job, item(), result(independent_recovery=True)))
        self.assertEqual(ext.gate(job, item(), result(code="waiting_for_user", manual_step="consent"))[0], "waiting_for_user")
        self.assertEqual(job["context"]["manual_step"], "consent")
        mismatch = result()
        mismatch.binding = "c"*64
        self.assertEqual(ext.gate(job, item(), mismatch)[0], "recovery")
        self.assertEqual(ext.gate(job, item(), ExecutorResult(code="offline"))[0], "awaiting_connection")

    def test_rollback_proof(self):
        job = self.job("rollback")
        self.assertEqual(ext.gate(job, item(), result(independent_recovery=True))[0], "recovery")
        self.assertIsNone(ext.gate(job, item(), result(independent_recovery=True, rollback_safe=True)))

    def test_authorization_and_replay(self):
        user = SimpleNamespace(user_id=uuid4(), user=SimpleNamespace(is_system_admin=False))
        key = "device-"+"1"*20
        with self.assertRaises(HTTPException):
            ext.confirm_risk(user, item(), "uninstall", key, key)
        body = ext.ExtensionStart(request_id=uuid4(), operation="setup", release="a"*64, config={"enabled": True})
        job = dict(operation="extension", device_id=key, actor=user.user_id, release=body.release,
                   context=dict(extension_id="fixture", initial_action="setup", initial_config=body.config))
        self.assertTrue(ext.same_request(job, user, body, key, "fixture"))
        self.assertFalse(ext.same_request(job, user, body.model_copy(update={"config": {"enabled": False}}), key, "fixture"))
        with self.assertRaises(HTTPException):
            ext.authorize(SimpleNamespace(user_id=uuid4(), user=user.user), job)


class DatabaseJobs(unittest.IsolatedAsyncioTestCase):
    async def test_idempotence_and_shared_agent_lock(self):
        import asyncio
        import os
        from unittest.mock import AsyncMock
        from fastapi import BackgroundTasks
        from sqlalchemy import delete
        from sqlalchemy.engine import make_url
        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
        from app.modules.infrastructure import deployments
        from app.modules.infrastructure.models import jobs, audit

        if os.environ.get("APP_ENV") != "test" or not os.environ.get("DATABASE_URL"):
            self.skipTest("Requires isolated migrated phone_server_test")
        url = make_url(os.environ["DATABASE_URL"])
        self.assertEqual(url.database, "phone_server_test")
        engine = create_async_engine(url)
        sessions = async_sessionmaker(engine)
        user = SimpleNamespace(user_id=uuid4(), user=SimpleNamespace(is_system_admin=False))
        key = "device-" + uuid4().hex[:20]
        body = ext.ExtensionStart(request_id=uuid4(), operation="setup", release="a"*64, config={"enabled": True})

        async def run(argument):
            async with sessions() as db:
                return await ext.start(key, "fixture", argument, db, user, BackgroundTasks())

        try:
            with patch.object(ext, "item_for", return_value=item()), patch.object(ext, "execute", AsyncMock(return_value=result())), patch.object(ext, "no_stream", AsyncMock()):
                # A duplicate still in flight may receive the deliberate fail-fast
                # 409; retrying the same request after completion must reuse its job.
                responses = await asyncio.gather(run(body), run(body), return_exceptions=True)
                completed = [v for v in responses if not isinstance(v, BaseException)]
                self.assertTrue(completed)
                for value in responses:
                    if isinstance(value, BaseException):
                        self.assertIsInstance(value, HTTPException)
                        self.assertEqual(value.status_code, 409)
                    else:
                        self.assertEqual(value.id, completed[0].id)
                self.assertEqual((await run(body)).id, completed[0].id)
                with self.assertRaises(HTTPException) as conflict:
                    await run(body.model_copy(update={"request_id": uuid4()}))
                self.assertEqual(conflict.exception.status_code, 409)
                with patch.object(deployments, "request", AsyncMock(return_value={"binding": "test", "release": "test"})), patch.object(deployments, "no_stream", AsyncMock()):
                    async with sessions() as db:
                        with self.assertRaises(HTTPException) as agent_conflict:
                            await deployments.start(key, deployments.Start(operation="install"), db, user, BackgroundTasks())
                        self.assertEqual(agent_conflict.exception.status_code, 409)
                async with sessions() as db:
                    self.assertIsNone(await deployments.load(db, key))
        finally:
            async with sessions.begin() as db:
                for table in (jobs, audit):
                    await db.execute(delete(table).where(table.c.device_id == key))
            await engine.dispose()


class WorkerTests(unittest.IsolatedAsyncioTestCase):
    async def test_apply_timeout_is_not_replayed_then_reconciles(self):
        from unittest.mock import AsyncMock, MagicMock
        job_id = uuid4()
        key = "device-"+"1"*20
        job = dict(id=job_id, device_id=key, binding="b"*64, release="a"*64,
                   context=dict(extension_id="fixture", action="setup", config={"enabled": True},
                                expected_agent=None, attempted=False),
                   state="running", version=1, step=0, logs=[], groups=["pending"]*3, active=True)
        db = AsyncMock()
        sessions = MagicMock()
        sessions.return_value.__aenter__.return_value = db
        dispatched = AsyncMock(side_effect=[result(), ExecutorResult(code="outcome_unknown"),
                                             ExecutorResult(code="offline")])
        with (patch.object(ext, "get_sessionmaker", return_value=sessions),
              patch.object(ext, "load", AsyncMock(return_value=job)),
              patch.object(ext, "item_for", return_value=item()),
              patch.object(ext, "identity", AsyncMock(return_value=None)),
              patch.object(ext, "save", AsyncMock()),
              patch.object(ext, "owns_worker", AsyncMock(return_value=True)),
              patch.object(ext, "execute", dispatched)):
            await ext.worker(key, "fixture", job_id, 1)
            self.assertEqual(job["state"], "recovery")
            self.assertTrue(job["context"]["attempted"])
            self.assertTrue(job["active"])
            self.assertEqual(dispatched.await_count, 3)
            ext.record(job, "running", "Explicit recheck")
            dispatched.reset_mock()
            dispatched.side_effect = [result()]
            await ext.worker(key, "fixture", job_id, job["version"])
            self.assertEqual(dispatched.await_count, 1)
            self.assertEqual(job["state"], "recovery")
            ext.record(job, "running", "Explicit recheck")
            dispatched.side_effect = [result(desired=True)]
            await ext.worker(key, "fixture", job_id, job["version"])
            self.assertEqual(job["state"], "completed")
            self.assertFalse(job["active"])

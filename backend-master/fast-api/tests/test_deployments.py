import asyncio
import os
import secrets
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy import delete
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.modules.infrastructure.deployments import Start, Transition, record, start, transition
from app.modules.infrastructure.models import jobs, audit


class Gates(unittest.TestCase):
    def test_version_and_step_required(self):
        job = dict(step=1, cancel=False, groups=["completed", "pending"], logs=[], version=1)
        record(job, "waiting_for_user", "Open Termux")
        with self.assertRaises(HTTPException):
            transition(job, Transition(action="continue", version=2, step=0))
        gate = Transition(action="continue", version=2, step=1)
        transition(job, gate)
        self.assertEqual(job["state"], "running")
        with self.assertRaises(HTTPException):
            transition(job, gate)
        transition(job, Transition(action="cancel", version=3, step=1))
        self.assertTrue(job["cancel"])
        self.assertTrue(job["active"])

    def test_bounded_logs(self):
        job = dict(step=0, groups=["pending"], logs=[], version=1)
        for _ in range(100):
            record(job, "failed", "Bearer " + secrets.token_urlsafe(32))
        self.assertEqual(len(job["logs"]), 80)
        self.assertEqual(job["logs"][0]["message"], "Private output suppressed")


@unittest.skipUnless(os.environ.get("APP_ENV") == "test", "isolated PostgreSQL only")
class Exclusive(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_start(self):
        url = make_url(os.environ["DATABASE_URL"])
        self.assertEqual(url.database, "phone_server_test")
        engine = create_async_engine(url)
        sessions = async_sessionmaker(engine)
        user = SimpleNamespace(user_id=uuid4(), user=SimpleNamespace(is_system_admin=False))
        key = "device-" + secrets.token_hex(10)

        async def run():
            async with sessions() as db:
                try:
                    await start(key, Start(operation="install"), db, user, BackgroundTasks())
                    return 202
                except HTTPException as exc:
                    return exc.status_code

        try:
            with patch("app.modules.infrastructure.deployments.request", AsyncMock(
                return_value={"binding": "test", "release": "test"}
            )):
                self.assertEqual(sorted(await asyncio.gather(run(), run())), [202, 409])
        finally:
            async with sessions.begin() as db:
                for table in (jobs, audit):
                    await db.execute(delete(table).where(table.c.device_id == key))
            await engine.dispose()

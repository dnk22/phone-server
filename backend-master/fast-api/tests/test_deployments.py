import asyncio
import os
import secrets
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from app.modules.infrastructure.deployments import (
    Start,
    Transition,
    record,
    start,
    transition,
)
from app.modules.infrastructure.models import audit, jobs
from fastapi import BackgroundTasks, HTTPException
from sqlalchemy import delete
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


class Gates(unittest.TestCase):
    def test_version_and_step_required(self):
        job = {
            "step": 1,
            "cancel": False,
            "groups": ["completed", "pending"],
            "logs": [],
            "version": 1,
        }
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
        job = {"step": 0, "groups": ["pending"], "logs": [], "version": 1}
        for _ in range(100):
            record(job, "failed", "Bearer " + secrets.token_urlsafe(32))
        self.assertEqual(len(job["logs"]), 80)
        self.assertEqual(job["logs"][0]["message"], "Private output suppressed")


@unittest.skipUnless(os.environ.get("APP_ENV") == "test" and os.environ.get("DATABASE_URL"), "isolated PostgreSQL only")
class Exclusive(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_start(self):
        url = make_url(os.environ["DATABASE_URL"])
        self.assertEqual(url.database, "phone_server_test")
        engine = create_async_engine(url)
        sessions = async_sessionmaker(engine)
        user = SimpleNamespace(
            user_id=uuid4(), user=SimpleNamespace(is_system_admin=False)
        )
        key = "device-" + secrets.token_hex(10)

        async def run():
            async with sessions() as db:
                try:
                    await start(
                        key, Start(operation="install"), db, user, BackgroundTasks()
                    )
                    return 202
                except HTTPException as exc:
                    return exc.status_code

        try:
            with patch(
                "app.modules.infrastructure.deployments.request",
                AsyncMock(return_value={"binding": "test", "release": "test"}),
            ), patch("app.modules.infrastructure.deployments.no_stream", new=AsyncMock()):
                self.assertEqual(sorted(await asyncio.gather(run(), run())), [202, 409])
        finally:
            async with sessions.begin() as db:
                for table in (jobs, audit):
                    await db.execute(delete(table).where(table.c.device_id == key))
            await engine.dispose()


@unittest.skipUnless(os.environ.get("APP_ENV") == "test" and os.environ.get("DATABASE_URL"), "isolated PostgreSQL only")
class DuplicateTicket(unittest.IsolatedAsyncioTestCase):
    async def test_second_live_ticket_rejected(self):
        from app.modules.infrastructure.enrollment import issue
        from app.modules.infrastructure.models import tickets as tickets_table
        from sqlalchemy import delete

        url = make_url(os.environ["DATABASE_URL"])
        self.assertEqual(url.database, "phone_server_test")
        engine = create_async_engine(url)
        sessions = async_sessionmaker(engine)
        key = "device-" + secrets.token_hex(10)
        try:
            async with sessions() as db:
                await issue(db, uuid4(), key)
            with self.assertRaises(HTTPException) as caught:
                async with sessions() as db:
                    await issue(db, uuid4(), key)
            self.assertEqual(caught.exception.status_code, 409)
        finally:
            async with sessions.begin() as db:
                await db.execute(
                    delete(tickets_table).where(tickets_table.c.device_id == key)
                )
            await engine.dispose()


class Recovery(unittest.IsolatedAsyncioTestCase):
    async def test_expired_worker_requires_operator_and_rejects_old_gate(self):
        from datetime import UTC, datetime, timedelta

        from app.modules.infrastructure import deployments

        user = SimpleNamespace(user_id=uuid4())
        job = {
            "actor": user.user_id,
            "step": 2,
            "version": 8,
            "active": True,
            "operation": "install",
            "state": "running",
            "cancel": False,
            "groups": ["completed", "completed", "running", "pending"],
            "logs": [],
            "updated_at": datetime.now(UTC) - timedelta(minutes=11),
        }
        with (
            patch.object(deployments, "load", AsyncMock(return_value=job)),
            patch.object(deployments, "save", AsyncMock()) as saved,
            patch.object(deployments, "dispatch", AsyncMock()) as dispatch,
        ):
            await deployments.latest("device-" + "f" * 20, None, user)
            saved.assert_awaited_once()
            dispatch.assert_not_awaited()
            self.assertEqual(job["state"], "recovery")
            with self.assertRaises(HTTPException):
                transition(job, Transition(step=2, version=8, action="continue"))

    async def test_non_admin_uninstall_even_with_confirmation(self):
        user = SimpleNamespace(
            user_id=uuid4(), user=SimpleNamespace(is_system_admin=False)
        )
        key = "device-" + secrets.token_hex(10)
        with self.assertRaises(HTTPException) as result:
            await start(
                key,
                Start(operation="uninstall", confirm=key, recovery_verified=True),
                None,
                user,
                BackgroundTasks(),
            )
        self.assertEqual(result.exception.status_code, 403)

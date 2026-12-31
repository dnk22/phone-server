"""Regression for short DB transactions and fail-closed recovery."""
import asyncio
import os
import secrets
import unittest
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException
from app.modules.automation.router import create_automation_device_stream
from app.modules.automation.schemas import AutomationStreamCreate
from app.modules.infrastructure.admission import Admission, reserve
from app.modules.infrastructure.models import admission_reservations as reservations


class StreamUncertainty(unittest.IsolatedAsyncioTestCase):
    async def test_ambiguous_result_retained_but_rejection_releases(self):
        for status, uncertain in [(409, False), (503, True)]:
            state = Admission()
            @asynccontextmanager
            async def stub(*args, **kwargs):
                yield state
            client = SimpleNamespace(status=AsyncMock(), post=AsyncMock(side_effect=AppException(
                code=ErrorCode.STREAM_SERVICE_UNAVAILABLE, message="test", status_code=status)))
            db = SimpleNamespace(commit=AsyncMock())
            with patch("app.modules.automation.router.reserve", stub), patch("app.modules.automation.router.no_jobs", AsyncMock()):
                with self.assertRaises(AppException):
                    await create_automation_device_stream("node", AutomationStreamCreate(), False, client, db)
            self.assertEqual(state.uncertain, uncertain)
            db.commit.assert_awaited_once()

    async def test_optional_service_preflight_does_not_retain(self):
        state = Admission()
        @asynccontextmanager
        async def stub(*args, **kwargs):
            yield state
        client = SimpleNamespace(post=AsyncMock(), status=AsyncMock(side_effect=AppException(
            code=ErrorCode.STREAM_SERVICE_UNAVAILABLE, message="test", status_code=503)))
        with patch("app.modules.automation.router.reserve", stub), patch("app.modules.automation.router.no_jobs", AsyncMock()):
            with self.assertRaises(AppException):
                await create_automation_device_stream("node", AutomationStreamCreate(), False, client, SimpleNamespace(commit=AsyncMock()))
        self.assertFalse(state.uncertain)
        client.post.assert_not_awaited()


@unittest.skipUnless(os.environ.get("APP_ENV") == "test" and os.environ.get("DATABASE_URL"), "isolated PostgreSQL only")
class RealReservations(unittest.IsolatedAsyncioTestCase):
    async def test_single_connection_can_serve_unrelated_node_and_unknown_survives(self):
        url = make_url(os.environ["DATABASE_URL"])
        self.assertEqual(url.database, "phone_server_test")
        engine = create_async_engine(url, pool_size=1, max_overflow=0, pool_timeout=2)
        sessions = async_sessionmaker(engine)
        a, b, c = ("device-" + secrets.token_hex(10) for _ in range(3))
        try:
            async with sessions() as db:
                async with reserve(db, a, b, operation="test"):
                    self.assertFalse(db.in_transaction())
                    self.assertEqual(engine.pool.checkedout(), 0)
                    async with sessions() as other:
                        with self.assertRaises(HTTPException) as conflict:
                            async with reserve(other, b, operation="test"):
                                self.fail("Conflicting alias admitted")
                        self.assertEqual(conflict.exception.status_code, 409)
                        await other.rollback()
                        async with reserve(other, c, operation="test"):
                            self.assertFalse(other.in_transaction())
                async with reserve(db, a, operation="test") as admission:
                    admission.uncertain = True
            async with sessions() as other:
                with self.assertRaises(HTTPException):
                    async with reserve(other, a, operation="test"):
                        self.fail("Uncertain outcome admitted")
                await other.rollback()
                ids = (await other.scalars(select(reservations.c.device_id).where(reservations.c.device_id.in_([a,b,c])))).all()
                self.assertEqual(ids, [a])
        finally:
            async with sessions.begin() as db:
                await db.execute(delete(reservations).where(reservations.c.device_id.in_([a,b,c])))
            await engine.dispose()

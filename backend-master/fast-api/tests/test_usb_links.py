"""Isolated PostgreSQL acceptance for administrative USB associations."""

import os
import secrets
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi import HTTPException, Response
from sqlalchemy import delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.modules.infrastructure.enrollment import claim, issue
from app.modules.infrastructure.models import audit, nodes, tickets
from app.modules.infrastructure.usb_links import bind_usb, links


@unittest.skipUnless(
    os.environ.get("APP_ENV") == "test" and os.environ.get("DATABASE_URL"),
    "Requires isolated DB",
)
class USBLinks(unittest.IsolatedAsyncioTestCase):
    async def test_confirmed_link_preserves_credentials_and_rejects_duplicates(self):
        url = make_url(os.environ["DATABASE_URL"])
        self.assertEqual(url.database, "phone_server_test")
        engine = create_async_engine(url)
        sessions = async_sessionmaker(engine)
        usb_id = "device-" + secrets.token_hex(10)
        ids = [usb_id]

        def installation():
            return SimpleNamespace(
                agent_id=uuid4(), name="Phone", proof=secrets.token_urlsafe(32)
            )

        async def invite_and_claim(body):
            async with sessions() as db:
                invitation = await issue(db, None)
                ids.append(invitation["device_id"])
                return await claim(db, invitation["token"], body)

        first_body = installation()
        try:
            first = await invite_and_claim(first_body)
            second = await invite_and_claim(installation())
            canonical = first["device_id"]

            async with sessions() as db:
                pending = await issue(db, None, usb_id)
            with patch(
                "app.modules.infrastructure.usb_links.request",
                new=AsyncMock(return_value={"raw_ids": {usb_id: usb_id}}),
            ), patch(
                "app.modules.infrastructure.usb_links.get_stream_client",
                return_value=SimpleNamespace(status=AsyncMock(return_value=SimpleNamespace(busy_ids=[]))),
            ):
                async with sessions() as db, db.begin():
                    self.assertTrue(await bind_usb(db, canonical, usb_id))
                async with sessions() as db, db.begin():
                    self.assertFalse(await bind_usb(db, canonical, usb_id))
                async with sessions() as db:
                    with self.assertRaises(HTTPException) as duplicate:
                        await bind_usb(db, second["device_id"], usb_id)
                    self.assertEqual(duplicate.exception.status_code, 409)
                async with sessions() as db:
                    with self.assertRaises(HTTPException) as missing:
                        await bind_usb(db, canonical, "device-" + "0" * 20)
                    self.assertEqual(missing.exception.status_code, 409)

            async with sessions() as db:
                from app.modules.infrastructure.enrollment import digest

                row = (await db.execute(
                    select(nodes).where(nodes.c.device_id == canonical)
                )).first()
                self.assertEqual(row.agent_id, first_body.agent_id)
                self.assertEqual(row.credential_digest, digest(first["credential"]))
                self.assertEqual(row.usb_device_id, usb_id)
                with self.assertRaises(HTTPException) as replay:
                    await claim(db, pending["token"], installation())
                self.assertEqual(replay.exception.status_code, 409)
            async with sessions() as db:
                with self.assertRaises(HTTPException) as reserved:
                    await issue(db, None, usb_id)
                self.assertEqual(reserved.exception.status_code, 409)
            key = secrets.token_hex(32)
            with patch(
                "app.modules.infrastructure.usb_links.get_settings",
                return_value=SimpleNamespace(AGENT_INTERNAL_KEY=key),
            ):
                async with sessions() as db:
                    req = SimpleNamespace(
                        client=SimpleNamespace(host="127.0.0.1"),
                        headers={"authorization": "Bearer " + key},
                    )
                    self.assertEqual((await links(req, Response(), db))[usb_id], canonical)
                    req.headers = {}
                    with self.assertRaises(HTTPException) as unauthorized:
                        await links(req, Response(), db)
                    self.assertEqual(unauthorized.exception.status_code, 401)
        finally:
            async with sessions() as db, db.begin():
                for table in (tickets, audit, nodes):
                    await db.execute(delete(table).where(table.c.device_id.in_(ids)))
            await engine.dispose()

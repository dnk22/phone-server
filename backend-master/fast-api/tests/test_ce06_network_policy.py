import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError

from app.modules.infrastructure.network_policy import catalog, Desired, Options, PolicyWrite, validate_desired, put_policy
from app.modules.infrastructure.admission import lock_node, no_jobs, no_stream

ID = "device-" + "a"*20


class PolicyValidation(unittest.TestCase):
    def test_closed_catalog(self):
        cfg = SimpleNamespace(AGENT_MASTER_ORIGINS="https://lan.example,https://wan.example",
            AGENT_WEB_LAN_ORIGINS="https://lan.example", AGENT_WEB_PUBLIC_ORIGINS="https://wan.example")
        choices, revision = catalog(cfg)
        self.assertEqual(len(choices), 2)
        self.assertEqual(len(revision), 64)
        cfg.AGENT_WEB_PUBLIC_ORIGINS = "https://unapproved.example"
        with self.assertRaises(HTTPException):
            catalog(cfg)

    def test_strict_and_prerequisites(self):
        kwargs = dict(expected_version=0, request_id=uuid4(), origin_catalog_revision="a"*64, confirm_device_id=ID)
        with self.assertRaises(ValidationError):
            PolicyWrite(**kwargs, arbitrary_url="http://localhost")
        with self.assertRaises(ValidationError):
            PolicyWrite(**(kwargs | {"expected_version": True}))
        opts = Options(enabled=True, lan_configured=True, overlay_configured=True, origins=[], origin_catalog_revision="a"*64)
        with self.assertRaises(HTTPException):
            validate_desired(PolicyWrite(**kwargs, lan_access="allow"), opts, {"usb_device_id": None}, Desired())
        self.assertTrue(validate_desired(PolicyWrite(**kwargs, lan_access="deny"), opts, {"usb_device_id": ID}, Desired()))
        self.assertFalse(validate_desired(PolicyWrite(**kwargs, lan_access="allow"), opts, {"usb_device_id": ID}, Desired()))


class Admission(unittest.IsolatedAsyncioTestCase):
    async def test_exact_target_before_io(self):
        body = PolicyWrite(expected_version=0, request_id=uuid4(), origin_catalog_revision="a"*64, confirm_device_id=ID)
        with self.assertRaises(HTTPException) as e:
            await put_policy("device-"+"b"*20, body, None, None)
        self.assertEqual(e.exception.status_code,403)

    async def test_fences_fail_closed(self):
        db = SimpleNamespace(scalar=AsyncMock(return_value=False))
        with self.assertRaises(HTTPException) as e:
            await lock_node(db, ID)
        self.assertEqual(e.exception.status_code,409)
        db.scalar.return_value = uuid4()
        with self.assertRaises(HTTPException):
            await no_jobs(db, ID)
        with patch("app.modules.infrastructure.admission.get_settings", return_value=SimpleNamespace(STREAM_SERVICE_ENABLED=True)), patch("app.modules.infrastructure.admission.get_stream_client", return_value=SimpleNamespace(status=AsyncMock(return_value=SimpleNamespace(busy_ids=[ID])))):
            with self.assertRaises(HTTPException) as e:
                await no_stream(ID)
            self.assertEqual(e.exception.status_code,409)
            await no_stream("device-"+"b"*20)

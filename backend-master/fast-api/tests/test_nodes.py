"""Explicit isolated database tests for Agent enrollment and authorization."""

import os
import secrets
import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url


@unittest.skipUnless(
    os.environ.get("APP_ENV") == "test" and os.environ.get("DATABASE_URL"),
    "Requires isolated DB",
)
class Nodes(unittest.TestCase):
    def test_claim_and_revoke(self):
        url = make_url(os.environ["DATABASE_URL"])
        self.assertEqual(url.database, "phone_server_test")
        from app.main import app

        auth = "/api/v1/auth"
        root = "/api/v1/infrastructure"
        data = dict(
            email=f"node-{uuid4().hex}@example.com", password=secrets.token_hex(24)
        )
        with (
            psycopg.connect(
                host=url.host,
                port=url.port,
                user=url.username,
                password=url.password,
                dbname=url.database,
                autocommit=True,
            ) as conn,
            TestClient(app) as c,
        ):
            self.assertEqual(c.get(root + "/nodes").status_code, 401)
            self.assertEqual(c.post(auth + "/register", json=data).status_code, 201)
            self.assertEqual(c.post(auth + "/login", json=data).status_code, 200)
            self.assertEqual(c.get(root + "/nodes").status_code, 403)
            self.assertEqual(c.post(root + "/invitations", json={}).status_code, 403)
            self.assertEqual(
                c.post(root + "/nodes/device-" + "0" * 20 + "/restart-ssh").status_code,
                403,
            )
            conn.execute(
                "UPDATE users SET is_system_admin=true WHERE email=%s", (data["email"],)
            )
            try:

                def invite():
                    r = c.post(root + "/invitations", json={})
                    self.assertEqual(r.status_code, 200)
                    return r.json()

                body = dict(
                    agent_id=str(uuid4()), name="Test", proof=secrets.token_urlsafe(32)
                )

                def claim(ticket, **changes):
                    return c.post(
                        "/api/v1/device-agents/enroll",
                        headers={"Authorization": "Bearer " + ticket["token"]},
                        json=dict(body, **changes),
                    )

                first = invite()
                self.assertEqual(claim(first, physical_id="forged").status_code, 422)
                self.assertEqual(claim(dict(token="X" * 43)).status_code, 401)
                r = claim(first)
                self.assertEqual(r.status_code, 200)
                self.assertTrue(r.json() == claim(first).json())
                self.assertEqual(
                    claim(first, proof=secrets.token_urlsafe(32)).status_code, 409
                )
                self.assertEqual(claim(invite()).status_code, 409)
                dead = invite()
                conn.execute(
                    "UPDATE agent_tickets SET expires_at=%s WHERE device_id=%s",
                    (datetime.now(UTC) - timedelta(seconds=1), dead["device_id"]),
                )
                self.assertEqual(claim(dead, agent_id=str(uuid4())).status_code, 401)
                endpoint = root + "/nodes/" + first["device_id"]
                with patch(
                    "app.modules.infrastructure.router.request",
                    new=AsyncMock(return_value={}),
                ):
                    self.assertFalse(c.get(endpoint).json()["online"])
                    self.assertEqual(
                        c.get(endpoint + "/logs?service=../private").status_code, 422
                    )
                    self.assertEqual(c.post(endpoint + "/revoke").status_code, 200)
                    self.assertEqual(claim(first).status_code, 409)
                    self.assertEqual(c.post(endpoint + "/restart-ssh").status_code, 404)
                from starlette.websockets import WebSocketDisconnect

                with self.assertRaises(WebSocketDisconnect):
                    with c.websocket_connect(
                        "/ws/v1/device-agents",
                        headers={"Authorization": "Bearer " + r.json()["credential"]},
                    ):
                        self.fail("revoked connection accepted")
                replacement = c.post(endpoint + "/reissue").json()
                self.assertEqual(
                    claim(replacement, agent_id=str(uuid4())).status_code, 409
                )
                renewed = claim(replacement).json()
                self.assertTrue(renewed["credential"] != r.json()["credential"])
                self.assertEqual(renewed["device_id"], first["device_id"])
                self.assertEqual(c.post(endpoint + "/reissue").status_code, 409)
            finally:
                conn.execute(
                    "UPDATE users SET is_system_admin=false WHERE email=%s",
                    (data["email"],),
                )

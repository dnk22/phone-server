"""Run explicitly against a migrated, seeded phone_server_test database."""
import os
import secrets
import unittest
from unittest.mock import patch

from asyncpg import InvalidPasswordError
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

from app.core.config import Settings, get_settings
from app.database.session import check_database_connection


class DatabaseSettingsTest(unittest.TestCase):
    def test_rejects_remote_or_inconsistent_targets(self):
        local = "postgresql+asyncpg://user:<password>@127.0.0.1:5433/phone_server_test"
        for runtime, migration in [
            (local.replace("127.0.0.1", "example.org"), None),
            (local + "?host=example.org", None),
            (local, local.replace("asyncpg", "psycopg").replace("_test", "_dev")),
            ("sqlite:///example.db", None),
        ]:
            with self.assertRaises(ValueError) as error:
                Settings(_env_file=None, APP_ENV="test", DATABASE_URL=runtime, MIGRATION_DATABASE_URL=migration)
            self.assertNotIn("<password>", str(error.exception))


class ConnectivityTest(unittest.IsolatedAsyncioTestCase):
    async def test_failed_auth_reports_unavailable(self):
        with patch("app.database.session.get_sessionmaker", side_effect=InvalidPasswordError()):
            self.assertFalse(await check_database_connection())


@unittest.skipUnless(
    os.environ.get("APP_ENV") == "test" and os.environ.get("DATABASE_URL"),
    "Requires explicit test environment",
)
class LocalPostgresTest(unittest.TestCase):
    def test_session_and_permissions(self):
        settings = get_settings()
        self.assertEqual(make_url(settings.DATABASE_URL).database, "phone_server_test")
        from app.main import app

        account = {"email": f"smoke-{secrets.token_hex(8)}@example.com", "password": secrets.token_hex(20)}
        with TestClient(app) as client:
            self.assertEqual(client.get("/ready").status_code, 200)
            self.assertEqual(client.get("/api/v1/admin/users").status_code, 401)
            self.assertEqual(client.post("/api/v1/auth/register", json=account).status_code, 201)
            login = client.post("/api/v1/auth/login", json=account)
            self.assertEqual(login.status_code, 200)
            cookies = login.headers.get_list("set-cookie")
            self.assertEqual(len(cookies), 2)
            self.assertTrue(all("httponly" in cookie.lower() for cookie in cookies))
            self.assertEqual(client.post("/api/v1/auth/refresh").status_code, 200)
            for path in ("auth/me", "auth/sessions", "products", "subscriptions/my",
                         "navigation/menus", "rbac/effective-permissions"):
                self.assertEqual(client.get("/api/v1/" + path).status_code, 200, path)
            self.assertEqual(client.get("/api/v1/admin/users").status_code, 403)
            self.assertTrue(client.post("/api/v1/auth/logout").is_success)
            self.assertEqual(client.get("/api/v1/auth/me").status_code, 401)

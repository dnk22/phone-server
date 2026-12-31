import unittest
from uuid import UUID, uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.observability import RequestTrace, trace_headers


class Correlation(unittest.TestCase):
    def test_external_request_id_is_generated_not_trusted_and_propagated(self):
        app = FastAPI()
        app.add_middleware(RequestTrace)
        @app.get("/probe")
        async def probe():
            return trace_headers()
        supplied = str(uuid4())
        with TestClient(app) as client:
            response = client.get("/probe", headers={"X-Request-ID": supplied})
            actual = response.headers["X-Request-ID"]
            self.assertNotEqual(actual, supplied)
            UUID(actual)
            self.assertEqual(response.json(), {"X-Request-ID": actual})
            self.assertNotEqual(client.get("/probe").headers["X-Request-ID"], actual)
        self.assertEqual(trace_headers(), {})

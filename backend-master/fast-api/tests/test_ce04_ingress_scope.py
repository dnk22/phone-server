import re
import unittest
from pathlib import Path
from app.modules.infrastructure.ingress import app
from app.main import app as core

ROOT = Path(__file__).resolve().parents[3]


class IngressScope(unittest.TestCase):
    def test_direct_only(self):
        self.assertTrue(app.state.direct_agent_ingress)
        self.assertFalse(getattr(core.state, "direct_agent_ingress", False))

    def test_template_scopes_origins(self):
        config = (ROOT/"deploy/cloudflare/config.yml").read_text()
        nginx = (ROOT/"deploy/cloudflare/nginx.conf").read_text()
        self.assertTrue(config.rstrip().endswith("service: http_status:404"))
        self.assertNotIn("noTLSVerify: true", config)
        services = re.findall(r"service: (\S+)", config)
        self.assertEqual(services, ["https://127.0.0.1:8443", "https://127.0.0.1:8444", "http_status:404"])
        agent = re.search(r"path: (.*)", config)[1]
        self.assertIsNotNone(re.fullmatch(agent, "/ws/v1/device-agents/verified"))
        self.assertIsNone(re.fullmatch(agent, "/ws/v1/device-agents"))
        self.assertIsNone(re.fullmatch(agent, "/internal/agent-usb-links"))
        viewer = re.search(r"location ~ (\S+) \{", nginx)[1]
        self.assertIsNotNone(re.fullmatch(viewer, "/ws/v1/streams/abc/view"))
        self.assertIsNone(re.fullmatch(viewer, "/ws/v1/streams/abc/ingest"))
        self.assertIn("location ^~ /internal/ { return 404; }", nginx)
        self.assertIn("location /ws/ { return 404; }", nginx)
        self.assertIn("access_log off;", nginx)

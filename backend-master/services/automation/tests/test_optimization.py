import asyncio
import copy
import unittest
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.integrations.device_agents import connections as conn
from app.application.devices.registry import DeviceRegistry
from app.domain.devices.models import AdbDeviceProbe


def sample(peer="192.168.1.2", caps=None):
    return {"device": {"model": None, "android_version": None, "link": "lan", "capabilities": caps or {}},
            "network": {"management_route": "configured", "active_address": peer, "lan_ip_candidate": peer,
                        "ssh_port": 18022, "adb_tcpip_ready": True, "adb_tcpip_port": 5555},
            "health": {}, "services": {"ssh_listening": True}, "checked_at": datetime.now(UTC).isoformat()}


class Optimization(unittest.IsolatedAsyncioTestCase):
    async def test_probe_is_independent_and_stale_route_result_discarded(self):
        node = SimpleNamespace(device_id="test-node", agent_id="agent", verified_peer="192.168.1.2", direct_ingress=True)
        session = conn.Session(None, {})
        session.raw = sample()
        session.snapshot = conn.composed(session, node)
        self.assertFalse(session.snapshot["network"]["adb_tcpip_ready"])
        entered, finish = asyncio.Event(), asyncio.Event()
        async def slow(*args):
            entered.set()
            await finish.wait()
            raw = args[2]
            raw["network"]["ssh_reachability"] = "ready"
            return raw
        devices = SimpleNamespace(update_reachability=AsyncMock())
        conn.live[node.device_id] = session
        try:
            with patch("app.application.devices.lan.resolve_snapshot", slow):
                conn.schedule_probe(node, session, devices)
                await asyncio.wait_for(entered.wait(), 1)
                # A→B→A during the running probe still invalidates old proof.
                session.route_generation += 2
                session.raw = sample()
                session.snapshot = conn.composed(session, node)
                finish.set()
                await session.probe_task
                devices.update_reachability.assert_not_awaited()
                self.assertFalse(session.snapshot["network"]["adb_tcpip_ready"])
                conn.schedule_probe(node, session, devices)
                await session.probe_task
                self.assertEqual(session.snapshot["network"]["ssh_reachability"], "ready")
                self.assertTrue(session.snapshot["network"]["adb_tcpip_ready"])
                devices.update_reachability.assert_awaited_once()
        finally:
            conn.live.pop(node.device_id, None)

    async def test_capability_removal_and_probe_never_refreshes_presence(self):
        registry = DeviceRegistry()
        await registry.attach("node", "agent", "test", sample(caps={"ssh": True, "logs": True}))
        old = (await registry.get("node")).agent.observed_at
        await registry.update_reachability("node", "agent", sample())
        self.assertEqual((await registry.get("node")).agent.observed_at, old)
        await registry.attach("node", "agent", "test", sample(caps={"logs": True}))
        self.assertNotIn("ssh", (await registry.get("node")).capabilities)
        sess = conn.Session(None, {}, snapshot=sample(caps={"logs": True}))
        self.assertTrue(conn.supports_action(sess, "logs.tail"))
        self.assertFalse(conn.supports_action(sess, "service.restart"))

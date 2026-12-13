import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

from app.application.devices.registry import DeviceRegistry
from app.core.config import get_settings
from app.domain.devices.models import AdbDeviceProbe
from app.integrations.device_agents.connections import live, router
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect


class Protocol(unittest.TestCase):
    def test_handshake_and_replacement(self):
        app = FastAPI()
        app.include_router(router)
        key = uuid4().hex
        settings = get_settings()
        with patch.object(settings, "AGENT_INTERNAL_KEY", key), TestClient(app) as c:
            self.assertEqual(c.get("/internal/nodes").status_code, 401)
            c.headers["Authorization"] = "Bearer " + key
            node = {
                "agent_id": str(uuid4()),
                "device_id": "device-" + "a" * 20,
                "name": "Test",
            }
            cap = dict(
                used_bytes=None, physical_total_bytes=None, usable_total_bytes=None
            )
            service = dict(state="unavailable", enabled=None)
            stamp = datetime.now(UTC).isoformat()
            sample = dict(
                device=dict(
                    model=None,
                    android_version=None,
                    arch="x",
                    version="2",
                    link="lan",
                    capabilities={},
                ),
                network=dict(
                    active_address=None,
                    interfaces={},
                    interface_addresses=[],
                    lan_ip_candidate=None,
                    ssh_port=18022,
                    adb_tcpip_ready=False,
                ),
                health=dict(
                    cpu=dict(usage_percent=None, max_frequency_hz=None),
                    memory=cap,
                    storage=cap,
                    battery=dict(level_percent=None, temperature_c=None, charging=None),
                    uptime_seconds=None,
                    updated_at=stamp,
                ),
                checked_at=stamp,
                services={
                    "sshd": service,
                    "device-agent": service,
                    "supervisor": None,
                    "ssh_listening": False,
                    "boot": False,
                },
            )

            def hello(ws):
                ws.send_json(node)
                return ws.receive_json()

            path = "/internal/nodes/socket"
            for invalid in [
                dict(protocol_version=1),
                dict(session_id=str(uuid4())),
                dict(device_id="fake"),
            ]:
                with c.websocket_connect(path) as ws:
                    msg = hello(ws)
                    self.assertFalse(live)
                    ws.send_json(dict(msg, type="ready", snapshot=sample, **invalid))
                    with self.assertRaises(WebSocketDisconnect):
                        ws.receive_json()
            with c.websocket_connect(path) as old:
                a = hello(old)
                old.send_json(dict(a, type="ready", snapshot=sample))
                self.assertEqual(old.receive_json()["type"], "ready.ack")
                with c.websocket_connect(path) as new:
                    b = hello(new)
                    new.send_json(dict(b, type="ready", snapshot=sample))
                    self.assertEqual(new.receive_json()["type"], "ready.ack")
                    with self.assertRaises(WebSocketDisconnect):
                        old.receive_json()
                    sample["health"]["battery"].update(
                        status="not_charging", health="good", charging=False,
                        plugged=True, power_sources=["ac"], voltage_mv=4079,
                        charge_counter_uah=2597726, max_charging_current_ua=976,
                        max_charging_voltage_uv=4079091, technology="Li-poly",
                    )
                    sample["health"]["memory"] = dict(
                        used_bytes=1751520 * 1024,
                        usable_total_bytes=5640832 * 1024,
                        physical_total_bytes=6 * 1024**3,
                        available_bytes=3889312 * 1024,
                    )
                    new.send_json(dict(b, type="heartbeat", snapshot=sample))
                    self.assertEqual(new.receive_json()["type"], "seen")
                    self.assertEqual(len(live), 1)
                    stored = c.get("/internal/nodes").json()[node["device_id"]]["health"]
                    self.assertEqual(stored["battery"]["status"], "not_charging")
                    self.assertEqual(stored["battery"]["voltage_mv"], 4079)
                    self.assertEqual(stored["memory"]["available_bytes"], 3889312 * 1024)
            self.assertFalse(live)


class Registry(unittest.IsolatedAsyncioTestCase):
    async def test_usb_reconciliation(self):
        devices = DeviceRegistry()
        probe = AdbDeviceProbe("usb", "verified", "Phone", None, None, None)
        identity = devices._canonical_device_id(probe.physical_id)
        await devices.attach(
            identity,
            "agent",
            "Phone",
            dict(
                device=dict(
                    model=None, android_version=None, capabilities={}, link="lan"
                ),
                network={},
                health={},
            ),
        )
        await devices.upsert_adb(probe)
        self.assertEqual(len(await devices.list()), 1)
        await devices.remove_adb("usb")
        self.assertEqual((await devices.get(identity)).presence_sources, ["agent"])
        await devices.disconnect_agent(identity)
        self.assertEqual(await devices.list(), [])


    async def test_agent_first_usb_link_survives_registry_restart(self):
        probe = AdbDeviceProbe("usb", "verified", "Phone", None, None, None)
        raw = DeviceRegistry._canonical_device_id(probe.physical_id)
        canonical = "device-" + "b" * 20
        snapshot = dict(
            device=dict(model=None, android_version=None, capabilities={}, link="lan"),
            network={}, health={},
        )
        for usb_first in (False, True):
            # Emulate a new Automation process loading the persisted Core map.
            devices = DeviceRegistry()
            await devices.configure_usb_aliases({raw: canonical})
            if usb_first:
                await devices.upsert_adb(probe)
            await devices.attach(canonical, "agent", "Phone", snapshot)
            await devices.upsert_adb(probe)
            self.assertEqual(len(await devices.list()), 1)
            self.assertEqual(await devices.usb_identities(), {raw: canonical})
            self.assertEqual(
                (await devices.get(canonical)).presence_sources, ["adb_usb", "agent"]
            )
            with self.assertRaises(RuntimeError):
                await devices.configure_usb_aliases({})
            await devices.remove_adb("usb")
            self.assertEqual((await devices.get(canonical)).presence_sources, ["agent"])
            await devices.upsert_adb(probe)
            self.assertEqual(len(await devices.list()), 1)
            await devices.disconnect_agent(canonical)
            self.assertEqual((await devices.get(canonical)).presence_sources, ["adb_usb"])


    async def test_reserved_identity_does_not_merge_another_physical_device(self):
        from app.core.errors import ServiceError

        devices = DeviceRegistry()
        probe = AdbDeviceProbe("usb", "other", "Phone", None, None, None)
        reserved = DeviceRegistry._canonical_device_id(probe.physical_id)
        await devices.configure_usb_aliases({"device-" + "f" * 20: reserved})
        with self.assertRaises(ServiceError):
            await devices.upsert_adb(probe)
        self.assertEqual(await devices.list(), [])


class Boundaries(unittest.IsolatedAsyncioTestCase):
    async def test_no_remote_or_loopback_adb(self):
        from unittest.mock import AsyncMock
        from app.application.devices.reachability import AdbReachabilityResolver
        from app.core.errors import ServiceError
        from app.domain.devices.models import AgentNetwork, AgentPresence, Device

        adb = AsyncMock()
        resolver = AdbReachabilityResolver(adb)
        for link, host in [
            ("lan", "127.0.0.1"), ("lan", "169.254.0.1"),
            ("lan", "192.154.19.103"), ("wan", "192.168.1.1"),
        ]:
            network = AgentNetwork(lan_ip_candidate=host, adb_tcpip_ready=True, adb_tcpip_port=5555)
            device = Device("id", "", "Phone", agent=AgentPresence("test", link, network))
            with self.assertRaises(ServiceError):
                await resolver.resolve(device)
        adb.connect_tcpip.assert_not_called()

    async def test_command_deadline_and_cleanup(self):
        import asyncio
        from unittest.mock import AsyncMock
        from fastapi import HTTPException
        from app.integrations.device_agents.connections import Command, Session, dispatch

        cmd = Command(command_id=uuid4(), action="agent.version", params={})
        with self.assertRaises(HTTPException) as offline:
            await dispatch("missing", cmd)
        self.assertEqual(offline.exception.status_code, 409)
        session = Session(AsyncMock(), {}, snapshot={"checked_at": datetime.now(UTC).isoformat()})
        session.ws.send_json.side_effect = asyncio.TimeoutError()
        with patch.dict(live, {"target": session}):
            with self.assertRaises(HTTPException) as timeout:
                await dispatch("target", cmd)
            self.assertEqual(timeout.exception.status_code, 504)
            self.assertFalse(session.pending)

    async def test_fresh_dispatch_returns_correlated_result(self):
        from unittest.mock import AsyncMock
        from app.integrations.device_agents.connections import Command, Session, dispatch

        session = Session(AsyncMock(), {}, snapshot={"checked_at": datetime.now(UTC).isoformat()})
        cmd = Command(command_id=uuid4(), action="agent.version", params={})

        async def reply(message):
            session.pending[message["command_id"]].set_result(
                {"command_id": message["command_id"], "ok": True, "result": {"version": "2"}}
            )

        session.ws.send_json.side_effect = reply
        with patch.dict(live, {"target": session}):
            response = await dispatch("target", cmd)
        self.assertEqual(response["command_id"], str(cmd.command_id))
        self.assertTrue(response["ok"])
        self.assertFalse(session.pending)

    async def test_stale_dispatch_never_sends_command(self):
        import time
        from unittest.mock import AsyncMock
        from fastapi import HTTPException
        from app.integrations.device_agents.connections import Command, Session, dispatch

        cmd = Command(command_id=uuid4(), action="service.restart", params={"service": "sshd"})
        for sample_age, heartbeat_age in [(36, 0), (-31, 0), (0, 31)]:
            session = Session(
                AsyncMock(), {},
                snapshot={"checked_at": (datetime.now(UTC) - timedelta(seconds=sample_age)).isoformat()},
                last_heartbeat=time.monotonic() - heartbeat_age,
            )
            with patch.dict(live, {"target": session}):
                with self.assertRaises(HTTPException) as stale:
                    await dispatch("target", cmd)
                self.assertEqual(stale.exception.status_code, 409)
                session.ws.send_json.assert_not_called()
                self.assertFalse(session.pending)

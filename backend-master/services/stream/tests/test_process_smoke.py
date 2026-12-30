"""Opt-in process-level protocol test; compiled Node mock adapter, no ADB or devices."""
import asyncio
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus

ROOT = Path(__file__).resolve().parents[1]
TOKEN = "stream-fixture-token-" + "x" * 32
GATEWAY_TOKEN = "gateway-fixture-token-" + "y" * 32


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class TargetStub(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.headers.get("Authorization") != "Bearer " + TOKEN:
            self.send_error(401)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"transport":"adb_usb","adb_target":"fixture-only","physical_id":"fixture-only"}')

    def log_message(self, *_args):
        pass


@unittest.skipUnless(os.environ.get("STREAM_PROCESS_SMOKE") == "1", "opt-in; build Gateway/Producer first")
class ProcessSmoke(unittest.IsolatedAsyncioTestCase):
    async def test_mock_stream_and_independent_lifecycle(self):
        stub = ThreadingHTTPServer(("127.0.0.1", 0), TargetStub)
        thread = threading.Thread(target=stub.serve_forever, daemon=True)
        thread.start()
        stopped = False
        processes = []
        with tempfile.TemporaryDirectory(prefix="stream-smoke-") as tmp:
            gateway_port, api_port = free_port(), free_port()
            while gateway_port == api_port:
                api_port = free_port()
            env = dict(os.environ, APP_ENV="test", STREAM_SERVICE_TOKEN=TOKEN,
                       SCREEN_STREAM_INTERNAL_TOKEN=GATEWAY_TOKEN,
                       AUTOMATION_SERVICE_URL=f"http://127.0.0.1:{stub.server_port}",
                       SCREEN_STREAM_GATEWAY_HOST="127.0.0.1", SCREEN_STREAM_GATEWAY_PORT=str(gateway_port),
                       SCREEN_STREAM_GATEWAY_INTERNAL_URL=f"http://127.0.0.1:{gateway_port}",
                       SCREEN_STREAM_GATEWAY_PUBLIC_URL=f"ws://127.0.0.1:{gateway_port}",
                       SCREEN_STREAM_PRODUCER_SOCKET_PATH=str(Path(tmp) / "producer.sock"),
                       SCREEN_STREAM_PRODUCER_ADAPTER="mock", SCREEN_STREAM_IDLE_TIMEOUT_SECONDS="2")
            headers = {"Authorization": "Bearer " + TOKEN}
            async def wait_ready(client):
                for _ in range(80):
                    try:
                        response = await client.get("/internal/v1/status", headers=headers)
                        if response.status_code == 200:
                            return
                    except httpx.RequestError:
                        pass
                    await asyncio.sleep(.1)
                self.fail("Stream processes did not become ready")
            try:
                for name, cwd, argv in [
                    ("gateway", ROOT / "gateway", ["node", "dist/server.js"]),
                    ("producer", ROOT / "producer", ["node", "dist/server.js"]),
                    ("api", ROOT, [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(api_port)]),
                ]:
                    with (Path(tmp) / (name + ".log")).open("w") as log:
                        processes.append(subprocess.Popen(argv, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT))
                async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{api_port}", timeout=4, trust_env=False) as client:
                    await wait_ready(client)
                    self.assertEqual((await client.get("/internal/v1/status")).status_code, 401)
                    path = "/api/v1/devices/fixture/streams"
                    async def create(control):
                        response = await client.post(path, headers=headers, json={"profile": "preview", "allow_control": control})
                        self.assertEqual(response.status_code, 201, response.text)
                        return response.json()
                    session = await create(True)
                    viewer = session["viewer"]
                    subprotocols = ["screen-stream.v1", "token." + viewer["token"]]
                    async with connect(viewer["ws_url"], subprotocols=subprotocols, proxy=None) as ws:
                        await ws.send(json.dumps({"type": "control.brightness.set", "protocol_version": 1, "level_percent": 37}))
                        kinds = set()
                        deadline = time.monotonic() + 4
                        while time.monotonic() < deadline and kinds != {"binary", "stream.init", "control.brightness.state"}:
                            data = await asyncio.wait_for(ws.recv(), 2)
                            if isinstance(data, bytes):
                                kinds.add("binary")
                            else:
                                msg = json.loads(data)
                                if msg["type"] == "stream.init":
                                    kinds.add("stream.init")
                                if msg["type"] == "control.brightness.state" and msg["level_percent"] == 37:
                                    kinds.add("control.brightness.state")
                        self.assertEqual(kinds, {"binary", "stream.init", "control.brightness.state"})
                        status = (await client.get("/internal/v1/status", headers=headers)).json()
                        self.assertEqual(status["states"]["fixture"], "streaming")
                        self.assertIn("fixture", status["busy_ids"])
                        self.assertEqual((await client.get(path + "/" + session["session_id"], headers=headers)).status_code, 403)
                        # Discovery service disappears; reuse and cleanup still work.
                        await asyncio.to_thread(stub.shutdown)
                        stub.server_close()
                        stopped = True
                        reused = await create(True)
                        self.assertEqual(reused["session_id"], session["session_id"])
                        response = await client.post("/api/v1/devices/other/streams", headers=headers, json={})
                        self.assertEqual(response.status_code, 503)
                        self.assertEqual((await client.delete(path + "/" + session["session_id"], headers=headers)).status_code, 204)
                    with self.assertRaises(InvalidStatus):
                        async with connect(viewer["ws_url"], subprotocols=subprotocols, proxy=None):
                            pass
                    for _ in range(20):
                        state = (await client.get("/internal/v1/status", headers=headers)).json()
                        if not state["busy_ids"]:
                            break
                        await asyncio.sleep(.1)
                    self.assertEqual(state["busy_ids"], [])
                    # Producer unavailable -> fail closed instead of reporting ready.
                    processes[1].terminate()
                    await asyncio.to_thread(processes[1].wait, 5)
                    self.assertEqual((await client.get("/internal/v1/status", headers=headers)).status_code, 503)
            except Exception:
                for f in Path(tmp).glob("*.log"):
                    print(f.name, f.read_text()[-3000:])
                raise
            finally:
                if not stopped:
                    await asyncio.to_thread(stub.shutdown)
                    stub.server_close()
                for p in processes:
                    if p.poll() is None:
                        p.terminate()
                for p in processes:
                    try:
                        p.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        p.kill()
                        p.wait()


@unittest.skipUnless(os.environ.get("STREAM_GATEWAY_SMOKE") == "1", "opt-in; build Gateway first")
class GatewaySmoke(unittest.IsolatedAsyncioTestCase):
    async def test_gateway_real_websocket_guard_and_relay(self):
        port = free_port()
        env = dict(os.environ, SCREEN_STREAM_INTERNAL_TOKEN=GATEWAY_TOKEN,
                   SCREEN_STREAM_GATEWAY_HOST="127.0.0.1", SCREEN_STREAM_GATEWAY_PORT=str(port))
        with tempfile.TemporaryDirectory(prefix="gateway-smoke-") as tmp:
            log_path = Path(tmp) / "gateway.log"
            with log_path.open("w") as log:
                p = subprocess.Popen(["node", "dist/server.js"], cwd=ROOT / "gateway", env=env, stdout=log, stderr=subprocess.STDOUT)
            try:
                async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=2) as client:
                    for _ in range(40):
                        try:
                            if (await client.get("/healthz")).status_code == 200:
                                break
                        except httpx.RequestError:
                            pass
                        await asyncio.sleep(.1)
                    headers = {"x-internal-token": GATEWAY_TOKEN}
                    path = "/internal/v1/stream-sessions"
                    self.assertEqual((await client.get(path)).status_code, 401)
                    for control in (False, True):
                        sid = "fixture-" + str(control)
                        data = {"session_id": sid, "device_id": "fixture", "profile": "preview",
                                "idle_timeout_seconds": 2, "ingest_token": "ingest-token-fixture",
                                "viewer_token": "viewer-token-fixture", "viewer_expires_at": "2099-01-01T00:00:00Z", "allow_control": control}
                        self.assertEqual((await client.post(path, headers=headers, json=data)).status_code, 201)
                        self.assertEqual((await client.post(path, headers=headers, json=dict(data, session_id=sid+"-duplicate"))).status_code, 409)
                        ws = f"ws://127.0.0.1:{port}/ws/v1/streams/{sid}"
                        with self.assertRaises(InvalidStatus):
                            async with connect(ws + "/view", subprotocols=["screen-stream.v1", "token.bad"], proxy=None):
                                pass
                        async with connect(ws + "/ingest", subprotocols=["screen-stream.v1"], additional_headers={"Authorization": "Bearer " + data["ingest_token"]}, proxy=None) as producer:
                            await producer.send(json.dumps({"type": "stream.init", "protocol_version": 1, "session_id": sid, "codec": "h264", "width": 10, "height": 20, "rotation": 0, "audio": {"enabled": False, "available": False, "codec": None}}))
                            async with connect(ws + "/view", subprotocols=["screen-stream.v1", "token." + data["viewer_token"]], proxy=None) as viewer:
                                self.assertEqual(json.loads(await asyncio.wait_for(viewer.recv(), 2))["type"], "stream.init")
                                self.assertEqual(json.loads(await asyncio.wait_for(producer.recv(), 2))["type"], "stream.keyframe-request")
                                await producer.send(b"PSS1fixture")
                                self.assertEqual(await asyncio.wait_for(viewer.recv(), 2), b"PSS1fixture")
                                command = {"type": "control.brightness.set", "protocol_version": 1, "level_percent": 37}
                                await viewer.send(json.dumps(command))
                                if control:
                                    self.assertEqual(json.loads(await asyncio.wait_for(producer.recv(), 2)), command)
                                else:
                                    with self.assertRaises(TimeoutError):
                                        await asyncio.wait_for(producer.recv(), .2)
                                state = (await client.get(path, headers=headers)).json()
                                self.assertEqual(state["sessions"][0]["state"], "streaming")
                                self.assertEqual((await client.delete(path + "/" + sid, headers=headers)).status_code, 204)
                        self.assertEqual((await client.get(path, headers=headers)).json(), {"sessions": []})
            except Exception:
                print(log_path.read_text()[-4000:])
                raise
            finally:
                p.terminate()
                try:
                    p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()

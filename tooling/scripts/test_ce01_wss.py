"""Opt-in CE-01 cross-process TLS smoke. Isolated ports/keys; simulated relay only."""
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "backend-master/fast-api"
AGENT = ROOT / "device-agent"

SERVER = r"""
import os, socket, json
import uvicorn
from app.modules.infrastructure import ingress
from pathlib import Path

async def relay(ws, *, credential=None, accepted=False):
    assert accepted and credential == "a" * 64
    Path(os.environ["CE_SMOKE_MARKER"]).write_text("authenticated")
    ids = {"protocol_version":2, "agent_id":"b24518e4-4819-4de5-a41e-3f2769b4f391",
           "device_id":"device-"+"1"*20,"session_id":"aa4518e4-4819-4de5-a41e-3f2769b4f391"}
    await ws.send_json(dict(ids, type="hello"))
    ready = await ws.receive_json()
    assert ready["type"] == "ready" and ready["agent_id"] == ids["agent_id"]
    assert ready["snapshot"]["network"]["active_address"] == "127.0.0.1"
    await ws.send_json(dict(ids, type="ready.ack"))
    await ws.close(code=1000)

ingress.relay = relay
sock=socket.socket(fileno=int(os.environ["CE_SMOKE_FD"]))
server=uvicorn.Server(uvicorn.Config(ingress.app, ssl_certfile=os.environ["CE_SMOKE_CERT"],
    ssl_keyfile=os.environ["CE_SMOKE_TLS_KEY"], ws_max_size=65536, log_level="warning"))
server.run(sockets=[sock])
"""

CLIENT = r"""
import asyncio, json, os
from pathlib import Path
from dataclasses import replace
from app.core.config import Settings
from app.connection import session
from app.connection_manager import EndpointRotation
from app.identity import save
from app.master_trust import trust, persist_trust

root=Path(os.environ["CE_SMOKE_HOME"])
(root/"state").mkdir(mode=0o700)
a,b,fake=json.loads(os.environ["CE_SMOKE_ORIGINS"])
state={"agent_id":"b24518e4-4819-4de5-a41e-3f2769b4f391","device_id":"device-"+"1"*20,
       "proof":"x"*43,"origin":a,"credential":"a"*64,"ws_path":"/ws/v1/device-agents"}
path=root/"state/identity.json"
save(path,state)
before=path.read_bytes()
settings=Settings(a,"smoke",root,18022,os.environ["CE_SMOKE_CERT"],candidates=(b,fake))
pinned=trust(settings,state)
assert pinned and not (root/"state/master-trust.json").exists()
cache={"device":{"link":"lan"},"network":{},"health":{},"services":{},"checked_at":"fixture"}
rotation=EndpointRotation()

async def visit(endpoint, expected, base=settings):
    ready=[]
    def accepted(origin):
        persist_trust(settings,state,pinned)
        rotation.ready(origin)
        ready.append(origin)
    try:
        await asyncio.wait_for(session(replace(base,origin=endpoint),state,cache,pinned,accepted),5)
    except Exception:
        pass
    assert ready == ([endpoint] if expected else []), (endpoint,ready)

async def main():
    assert rotation.choose(settings,state,pinned).origin == a
    await visit(a,True)
    rotation.failed_at(a)
    assert rotation.choose(settings,state,pinned).origin == b
    await visit(b,False,replace(settings,ca=None))
    await visit(b,True)
    assert EndpointRotation().choose(settings,state,pinned).origin == b
    await visit(fake,False)
    assert path.read_bytes() == before
    assert trust(replace(settings,origin=b),state) == pinned
    print("PASS real TLS/WSS proof, ready, verified endpoint change, wrong Master/TLS refusal and preserved enrollment")

asyncio.run(main())
"""


def run():
    processes = []
    sockets = []
    with TemporaryDirectory(prefix="ce01-wss-") as directory:
        root = Path(directory)
        root.chmod(0o700)
        for name in ("master", "fake"):
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(root/name)], check=True)
        cert, tls_key = root/"tls.crt", root/"tls.key"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-keyout", str(tls_key), "-out", str(cert), "-days", "1",
                        "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(3):
            sock = socket.socket()
            sock.bind(("127.0.0.1", 0))
            sockets.append(sock)
        origins = ["https://127.0.0.1:" + str(s.getsockname()[1]) for s in sockets]
        markers = [root / ("relay-" + str(i)) for i in range(3)]
        env = {**os.environ, "APP_ENV": "test", "CE_SMOKE_CERT": str(cert),
               "CE_SMOKE_TLS_KEY": str(tls_key)}
        # Remove any inherited database settings; relay deliberately simulated.
        env.pop("DATABASE_URL", None)
        env.pop("MIGRATION_DATABASE_URL", None)
        try:
            for i, sock in enumerate(sockets):
                child = {**env, "CE_SMOKE_FD": str(sock.fileno()), "CE_SMOKE_MARKER": str(markers[i]),
                         "AGENT_MASTER_KEY_PATH": str(root/("fake" if i == 2 else "master")),
                         "AGENT_MASTER_ORIGINS": origins[2] if i == 2 else ",".join(origins[:2])}
                processes.append(subprocess.Popen([sys.executable, "-c", SERVER], cwd=CORE, env=child,
                                                  pass_fds=(sock.fileno(),)))
            context = ssl.create_default_context(cafile=str(cert))
            for endpoint, process in zip(origins, processes):
                for _ in range(50):
                    if process.poll() is not None:
                        raise RuntimeError("Smoke server exited")
                    try:
                        with urllib.request.urlopen(endpoint + "/api/v1/device-agents/master-profile",
                                                    context=context, timeout=.3) as response:
                            assert response.status == 200
                        break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise RuntimeError("Smoke server not ready")
            home = root / "agent"
            home.mkdir(mode=0o700)
            subprocess.run([sys.executable, "-c", CLIENT], cwd=AGENT,
                           env={**env, "CE_SMOKE_HOME": str(home), "CE_SMOKE_ORIGINS": json.dumps(origins)},
                           check=True, timeout=30)
            assert markers[0].exists() and markers[1].exists()
            assert not markers[2].exists(), "Wrong Master received Agent credential"
        finally:
            for process in processes:
                process.terminate()
            for process in processes:
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            for sock in sockets:
                sock.close()


if __name__ == "__main__":
    run()

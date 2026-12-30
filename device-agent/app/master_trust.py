"""CE-01: pin the existing TLS Master and prove identity before sending bearer."""

import asyncio
import base64
import hashlib
import http.client
import json
import re
import secrets
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from app.identity import save

NAMESPACE = "phone-server-master-v1"
PATH = "/ws/v1/device-agents/verified"


def https_origin(value):
    if not isinstance(value, str) or len(value) > 512:
        raise ValueError("Invalid origin")
    url = urlsplit(value)
    if (
        url.scheme != "https" or not url.hostname or url.username is not None
        or url.password is not None or url.path or url.query or url.fragment
        or any(c.isspace() or c in "\\?#" for c in value) or url.port == 0
        or not re.fullmatch(r"[a-zA-Z0-9.:[\]-]+", url.netloc)
    ):
        raise ValueError("Invalid HTTPS origin")
    host = url.hostname.lower()
    if ":" in host:
        host = "[" + host + "]"
    return "https://" + host + (f":{url.port}" if url.port not in (None, 443) else "")


def validate_profile(data):
    if not isinstance(data, dict) or set(data) != {"version", "master_id", "public_key"} or type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("Invalid Master profile")
    key = data["public_key"]
    if not isinstance(key, str) or not re.fullmatch(r"ssh-ed25519 [A-Za-z0-9+/]+={0,2}", key):
        raise ValueError("Invalid Master key")
    blob = base64.b64decode(key.split()[1], validate=True)
    if len(blob) != 51 or blob[:19] != b"\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20":
        raise ValueError("Invalid Master key")
    if key != "ssh-ed25519 " + base64.b64encode(blob).decode("ascii"):
        raise ValueError("Noncanonical Master key")
    if data["master_id"] != "sha256:" + hashlib.sha256(blob).hexdigest():
        raise ValueError("Master ID/key mismatch")
    return data


def read_profile(path: Path, agent_id=None):
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Invalid Master trust path")
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_mode & 0o077 or path.stat().st_size > 4096:
        raise ValueError("Master trust must be private")
    data = json.loads(path.read_text())
    if not isinstance(data, dict) or set(data) != {"agent_id", "profile"} or (agent_id is not None and data["agent_id"] != agent_id):
        raise ValueError("Master trust belongs to another installation")
    return validate_profile(data["profile"])


def approved_bootstrap(settings, state):
    """Only a locally approved profile, transported by trusted USB/manual setup."""
    path = settings.home / "config/master-profile.json"
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Invalid bootstrap profile path")
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_mode & 0o077 or path.stat().st_size > 4096:
        raise ValueError("Bootstrap profile must be private")
    profile = validate_profile(json.loads(path.read_text()))
    if not settings.origin.startswith("https://"):
        raise ValueError("Bootstrap requires HTTPS")
    pinned = read_profile(settings.home / "state/master-trust.json", state["agent_id"])
    if pinned is not None and pinned != profile:
        raise ValueError("Bootstrap differs from existing pin")
    if "credential" in state:
        # Existing installations still migrate using their original authenticated origin.
        return pinned
    persist_trust(settings, state, profile)
    return profile


def fetch_profile(settings):
    # Bootstrap only from the previously enrolled HTTPS origin; never from
    # another candidate or from plaintext loopback. No bearer is sent.
    if not settings.origin.startswith("https://"):
        return None
    url = urlsplit(https_origin(settings.origin))
    client = http.client.HTTPSConnection(url.hostname, url.port, timeout=8, context=settings.tls())
    try:
        client.request("GET", "/api/v1/device-agents/master-profile", headers={"Accept": "application/json"})
        response = client.getresponse()
        if response.status == 404:  # old/unconfigured Master; legacy origin only
            return None
        if response.status != 200:
            raise ValueError("Master profile unavailable")
        body = response.read(4097)
        if len(body) > 4096:
            raise ValueError("Oversized Master profile")
        return validate_profile(json.loads(body))
    finally:
        client.close()


def trust(settings, state):
    path = settings.home / "state/master-trust.json"
    pinned = read_profile(path, state["agent_id"])
    if pinned is not None:
        return pinned
    if state.get("origin") != settings.origin:
        raise ValueError("Cannot migrate from a different origin")
    return fetch_profile(settings)


def persist_trust(settings, state, profile):
    # Pin only after proof and authenticated ready acknowledgement succeeded.
    path = settings.home / "state/master-trust.json"
    current = read_profile(path, state["agent_id"])
    if current is None:
        save(path, {"agent_id": state["agent_id"], "profile": validate_profile(profile)})
    elif current != profile:
        raise ValueError("Master trust changed; local recovery required")


def verify(proof, pinned, endpoint, nonce):
    if not isinstance(proof, dict) or set(proof) != {"version", "master_id", "public_key", "type", "origin", "nonce", "signature"}:
        raise ValueError("Invalid Master proof")
    if (
        proof["type"] != "master.proof" or proof["origin"] != https_origin(endpoint)
        or proof["nonce"] != nonce
        or validate_profile({k: proof[k] for k in pinned}) != pinned
    ):
        raise ValueError("Master proof mismatch")
    signature = proof["signature"]
    if not isinstance(signature, str) or len(signature) > 4096:
        raise ValueError("Invalid Master signature")
    payload = f"{NAMESPACE}\n{pinned['master_id']}\n{https_origin(endpoint)}\n{PATH}\n{nonce}\n".encode("ascii")
    # OpenSSH is already a native prerequisite. No new binary Python package.
    with TemporaryDirectory() as directory:
        root = Path(directory)
        allowed, sig = root / "allowed", root / "signature"
        allowed.write_text("master " + pinned["public_key"] + "\n")
        sig.write_text(signature)
        try:
            process = subprocess.run(
                ["ssh-keygen", "-Y", "verify", "-f", str(allowed), "-I", "master",
                 "-n", NAMESPACE, "-s", str(sig)],
                input=payload, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=3,
            )
        except (OSError, subprocess.SubprocessError):
            raise ValueError("Master proof verifier unavailable") from None
        if process.returncode:
            raise ValueError("Master signature rejected")


async def verify_channel(ws, pinned, endpoint):
    nonce = secrets.token_hex(32)
    await asyncio.wait_for(ws.send(json.dumps({"type": "master.challenge", "origin": https_origin(endpoint), "nonce": nonce})), 5)
    raw = await asyncio.wait_for(ws.recv(), 10)
    if not isinstance(raw, str) or len(raw.encode()) > 8192:
        raise ValueError("Oversized Master proof")
    await asyncio.to_thread(verify, json.loads(raw), pinned, endpoint, nonce)


async def prove(ws, pinned, endpoint, credential):
    await verify_channel(ws, pinned, endpoint)
    # Same WebSocket/TLS channel as verified proof. Never authorize a second
    # connection on the strength of a proof from the first.
    await asyncio.wait_for(ws.send(json.dumps({"type": "agent.authenticate", "credential": credential})), 5)

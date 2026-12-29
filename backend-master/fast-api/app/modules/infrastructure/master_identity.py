"""CE-01 Master identity proof. A dedicated key is not an SSH login key."""

import asyncio
import base64
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import HTTPException, WebSocket

from app.core.config import get_settings

NAMESPACE = "phone-server-master-v1"
PATH = "/ws/v1/device-agents/verified"
NONCE = re.compile(r"[0-9a-f]{64}")
# Limit unauthenticated cryptographic subprocesses; no request-supplied path.
slots = asyncio.Semaphore(4)
handshakes = asyncio.Semaphore(16)


def origin(value: str) -> str:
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


def profile(public: str) -> dict:
    parts = public.split()
    if len(parts) < 2 or parts[0] != "ssh-ed25519":
        raise ValueError("Expected Ed25519 public key")
    blob = base64.b64decode(parts[1], validate=True)
    if len(blob) != 51 or blob[:19] != b"\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20":
        raise ValueError("Invalid Ed25519 public key")
    return {
        "version": 1,
        "master_id": "sha256:" + hashlib.sha256(blob).hexdigest(),
        "public_key": "ssh-ed25519 " + base64.b64encode(blob).decode("ascii"),
    }


def message(master_id: str, endpoint: str, nonce: str) -> bytes:
    if not NONCE.fullmatch(nonce):
        raise ValueError("Invalid nonce")
    return f"{NAMESPACE}\n{master_id}\n{origin(endpoint)}\n{PATH}\n{nonce}\n".encode("ascii")


def configured() -> tuple[Path, set[str]]:
    cfg = get_settings()
    if not cfg.AGENT_MASTER_KEY_PATH and not cfg.AGENT_MASTER_ORIGINS:
        raise HTTPException(404, "Master identity not enabled")
    try:
        p = Path(cfg.AGENT_MASTER_KEY_PATH)
        if not p.is_absolute() or p.is_symlink() or p.parent.is_symlink():
            raise ValueError()
        key_stat, parent_stat = p.stat(), p.parent.stat()
        if (
            not stat.S_ISREG(key_stat.st_mode) or key_stat.st_mode & 0o077
            or parent_stat.st_mode & 0o077 or key_stat.st_uid != os.geteuid()
            or parent_stat.st_uid != os.geteuid()
        ):
            raise ValueError()
        endpoints = {origin(item.strip()) for item in cfg.AGENT_MASTER_ORIGINS.split(",")}
        if not 1 <= len(endpoints) <= 8:
            raise ValueError()
        return p, endpoints
    except (OSError, ValueError):
        raise HTTPException(503, "Master identity configuration unavailable") from None


def run(args: list[str], data: bytes = b"") -> bytes:
    try:
        result = subprocess.run(
            ["ssh-keygen", *args], input=data, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=3, check=True,
        )
        if len(result.stdout) > 4096:
            raise ValueError()
        return result.stdout
    except (OSError, subprocess.SubprocessError, ValueError):
        raise HTTPException(503, "Master identity signing unavailable") from None


def public_profile(key: Path) -> dict:
    try:
        return profile(run(["-y", "-P", "", "-f", str(key)]).decode("ascii"))
    except (UnicodeError, ValueError):
        raise HTTPException(503, "Invalid Master identity key") from None


def sign(key: Path, endpoint: str, nonce: str) -> dict:
    info = public_profile(key)
    sig = run(["-Y", "sign", "-f", str(key), "-n", NAMESPACE],
              message(info["master_id"], endpoint, nonce))
    return {**info, "type": "master.proof", "origin": endpoint, "nonce": nonce,
            "signature": sig.decode("ascii")}


def checked_endpoint(scheme: str, host: str, endpoints: set[str]) -> str:
    if scheme not in ("https", "wss"):
        raise ValueError("HTTPS required")
    endpoint = origin("https://" + host)
    if endpoint not in endpoints:
        raise ValueError("Unconfigured endpoint")
    return endpoint


async def bounded_json(ws: WebSocket, limit: int = 4096) -> dict:
    raw = await asyncio.wait_for(ws.receive_text(), 8)
    if len(raw.encode()) > limit:
        raise ValueError("Oversized handshake")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Invalid handshake")
    return data


async def authenticate(ws: WebSocket) -> dict:
    key, endpoints = configured()
    endpoint = checked_endpoint(ws.url.scheme, ws.headers.get("host", ""), endpoints)
    # Bound the number of simultaneous public signing operations; waiting
    # clients receive a retryable close instead of spawning more processes.
    if slots.locked() or handshakes.locked():
        raise HTTPException(503, "Master identity busy")
    async with handshakes, asyncio.timeout(18):
        await ws.accept()
        challenge = await bounded_json(ws)
        if (
            set(challenge) != {"type", "origin", "nonce"}
            or challenge["type"] != "master.challenge"
            or challenge["origin"] != endpoint
            or not isinstance(challenge["nonce"], str)
            or not NONCE.fullmatch(challenge["nonce"])
        ):
            raise ValueError("Invalid challenge")
        async with slots:
            proof = await asyncio.to_thread(sign, key, endpoint, challenge["nonce"])
        await ws.send_json(proof)
        auth = await bounded_json(ws)
        if (
            auth.get("type") == "agent.authenticate"
            and set(auth) == {"type", "credential"}
            and isinstance(auth["credential"], str)
            and re.fullmatch(r"[0-9a-f]{64}", auth["credential"])
        ):
            return auth
        if (
            auth.get("type") == "agent.enroll"
            and set(auth) == {"type", "invitation", "body"}
            and isinstance(auth["invitation"], str)
            and re.fullmatch(r"[A-Za-z0-9_-]{43}", auth["invitation"])
            and isinstance(auth["body"], dict)
        ):
            return auth
        raise ValueError("Invalid Agent authentication")

"""Explicitly enabled, transport-scoped USB reverse recovery.

No adoption of preexisting mappings. Ownership is process-local and
conservative after transport loss. Unknown mappings need operator review.
"""
import asyncio
from dataclasses import dataclass
import logging
import fcntl
import re
import socket
import ssl
import subprocess
from urllib.parse import urlsplit

from app.core.config import get_settings
from .artifacts import CACHE, CERT, run
from .target import Target, Gate

REMOTE, LOCAL = "tcp:18443", "tcp:8443"
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Owned:
    serial: str
    transport: str
    physical: str
    device_id: str


def configured_ids():
    cfg = get_settings()
    return {v.strip() for v in cfg.PHONE_USB_REVERSE_DEVICE_IDS.split(",")
            if re.fullmatch(r"device-[0-9a-f]{20}", v.strip())}


def transport(serial, physical, device_id):
    cfg = get_settings()
    if (not re.fullmatch(r"[A-Za-z0-9_-]{4,80}", serial)
            or serial != physical
            or serial in {x.strip() for x in cfg.PROTECTED_DEVICE_SERIALS.split(",")}
            or device_id in {x.strip() for x in cfg.PROTECTED_DEVICE_IDS.split(",")}):
        raise Gate("Protected or invalid USB identity")
    rows = [r.split() for r in run(cfg.ADB_PATH, "devices", "-l", timeout=5).splitlines()
            if r.split()[:1] == [serial]]
    if len(rows) != 1 or len(rows[0]) < 3 or rows[0][1] != "device":
        raise Gate("USB transport unavailable")
    ids = [s.split(":", 1)[1] for s in rows[0] if re.fullmatch(r"transport_id:[0-9]+", s)]
    if len(ids) != 1 or not any(s.startswith("usb:") for s in rows[0]):
        raise Gate("Verified physical transport required")
    record = Owned(serial, ids[0], physical, device_id)
    if command(record, "shell", "getprop", "ro.serialno") != physical:
        raise Gate("USB physical identity mismatch")
    return record


def command(record, *args):
    return run(get_settings().ADB_PATH, "-t", record.transport, *args, timeout=5)


def mappings(record):
    entries = []
    for line in command(record, "reverse", "--list").splitlines():
        columns = line.split()
        if len(columns) != 3:
            raise Gate("Unknown reverse mapping format")
        entries.append(tuple(columns[-2:]))
    return entries


def verified(record):
    return transport(record.serial, record.physical, record.device_id) == record


def loopback_only(record):
    """Fail closed if device cannot expose the actual listener scope."""
    rows = command(record, "shell", "ss", "-ltn").splitlines()
    addresses = []
    for line in rows:
        cols = line.split()
        if len(cols) >= 4 and cols[0] == "LISTEN" and cols[3].endswith(":18443"):
            addresses.append(cols[3])
    return bool(addresses) and all(x in ("127.0.0.1:18443", "[::1]:18443", "::1:18443") for x in addresses)


def ingress_ready():
    url = urlsplit(get_settings().PHONE_MASTER_URL)
    if url.scheme != "https" or not url.hostname or url.port != 8443:
        raise Gate("Configured TLS ingress required")
    ctx = ssl.create_default_context(cafile=str(CERT))
    with socket.create_connection(("127.0.0.1", 8443), timeout=3) as raw:
        with ctx.wrap_socket(raw, server_hostname=url.hostname):
            pass


def create(record):
    with (CACHE / (record.device_id + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return _create(record)


def _create(record):
    if not verified(record):
        raise Gate("USB binding changed")
    if any(a == REMOTE for a, _ in mappings(record)):
        raise Gate("USB reverse mapping already exists; ownership unknown")
    # The prior verified USB SSH host key and installed identity are required,
    # including when Wi-Fi or Agent are offline.
    from .lifecycle import identity
    Target(record.serial, record.physical, record.device_id).ssh(18022, identity(record.device_id))
    ingress_ready()
    if not verified(record):
        raise Gate("USB binding changed")
    command(record, "reverse", "--no-rebind", REMOTE, LOCAL)
    try:
        if not verified(record) or (REMOTE, LOCAL) not in mappings(record) or not loopback_only(record):
            raise Gate("USB reverse listener scope unavailable")
    except Exception:
        remove(record)
        raise


def remove(record):
    """Only remove the exact, still-owned mapping on the same transport."""
    try:
        if verified(record) and (REMOTE, LOCAL) in mappings(record):
            command(record, "reverse", "--remove", REMOTE)
            return True
    except (OSError, ValueError, Gate, subprocess.SubprocessError):
        pass
    return False


class ReverseManager:
    def __init__(self):
        self.owned = {}
        self.failed = set()
        self.lock = asyncio.Lock()

    def _reconcile(self, devices):
        enabled = configured_ids()
        wanted = {d.device_id: d for d in devices if d.adb_usb and d.device_id in enabled}
        for key, record in list(self.owned.items()):
            if key not in wanted:
                remove(record)
                self.owned.pop(key)
                continue
            try:
                same = verified(record)
                exists = same and (REMOTE, LOCAL) in mappings(record) and loopback_only(record)
            except (OSError, ValueError, Gate, subprocess.SubprocessError):
                exists = False
            if not exists:
                remove(record)
                self.owned.pop(key)
        active = set()
        for key, d in wanted.items():
            if key in self.owned:
                continue
            record = None
            try:
                record = transport(d.adb_usb.serial, d.physical_id, key)
                active.add(record)
                if record in self.failed:
                    continue
                create(record)
                self.owned[key] = record
                logger.info("Authorized USB recovery mapping created")
            except (OSError, ValueError, Gate, subprocess.SubprocessError):
                if record is not None:
                    self.failed.add(record)
                logger.warning("USB recovery unavailable; existing SSH provisioning retained")
        self.failed.intersection_update(active)

    async def reconcile(self, devices):
        if not configured_ids() and not self.owned:
            return
        async with self.lock:
            # Do not abandon the worker mid-mapping on shutdown/cancellation.
            work = asyncio.create_task(asyncio.to_thread(self._reconcile, devices))
            try:
                await asyncio.shield(work)
            except asyncio.CancelledError:
                await work
                raise

    async def close(self):
        async with self.lock:
            for record in list(self.owned.values()):
                await asyncio.to_thread(remove, record)
            self.owned.clear()

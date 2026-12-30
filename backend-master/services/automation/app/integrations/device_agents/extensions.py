"""Closed extension executor. Only reviewed adapter implementations may mutate."""
import asyncio
import fcntl
import hashlib
import re
import subprocess

from fastapi import HTTPException

from app.core.config import get_settings
from app.core.errors import ServiceError
from app.dependencies import get_container
from app.integrations.provisioning.artifacts import CACHE, ROOT
from app.integrations.provisioning.target import Gate, Target

from .extension_types import Request, Observation, Result, BoundTarget, Adapter, RISKY


# Explicitly reviewed registrations are added by provider phases. Tests use fixtures.
ADAPTERS: dict[str, Adapter] = {}


def verify_artifacts(body, adapter):
    root = ROOT / "deploy" / "extensions"
    directory = root / body.extension_id
    if root.is_symlink() or directory.is_symlink():
        return False
    # Manifest bytes and artifacts must match pins in the reviewed adapter.
    files = (("manifest.json", adapter.release), *adapter.artifacts)
    for name, expected in files:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}", name):
            return False
        file = directory / name
        if file.is_symlink() or not file.is_file() or file.stat().st_size > 512 * 1024**2:
            return False
        with file.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                return False
    return True


def bind(body, adapter, device):
    settings = get_settings()
    if (body.device_id in {s.strip() for s in settings.PROTECTED_DEVICE_IDS.split(",")}
            or device.physical_id in {s.strip() for s in settings.PROTECTED_DEVICE_SERIALS.split(",")}):
        raise Gate("Protected target")
    agent = device.agent
    actual = agent.agent_id if agent and agent.fresh() else None
    expected = str(body.expected_agent) if body.expected_agent else None
    if actual is not None and actual != expected:
        raise Gate("Identity changed")
    if device.adb_usb and "usb" in adapter.target_modes:
        usb = Target(device.adb_usb.serial, device.physical_id, body.device_id)
        binding = hashlib.sha256(f"usb:{body.device_id}:{usb.binding}:{expected}".encode()).hexdigest()
        return BoundTarget(body.device_id, "usb", binding, usb, expected, agent, device)
    if actual is not None and "agent" in adapter.target_modes:
        binding = hashlib.sha256(f"agent:{body.device_id}:{actual}".encode()).hexdigest()
        return BoundTarget(body.device_id, "agent", binding, None, actual, agent, device)
    return None


def perform(body, adapter, device):
    try:
        CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (CACHE / (body.device_id + ".lock")).open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if body.release != adapter.release or not verify_artifacts(body, adapter):
                return Result(code="artifact_mismatch")
            target = bind(body, adapter, device)
            if target is None:
                return Result(code="offline")
            if body.binding and body.binding != target.binding:
                return Result(code="target_changed")
            if body.operation != "status" and body.operation not in adapter.operations:
                return Result(code="unsupported")
            adapter.validate(body, target)
            result = adapter.inspect(body, target)
            result.binding = target.binding
            if body.phase == "inspect":
                return result
            if body.operation == "status" or not body.job_id or not body.binding:
                return Result(code="unsupported")
            if result.code != "ready" or not result.observation.fresh() or result.desired:
                return result if result.observation.fresh() else Result(code="outcome_unknown")
            if body.operation == "rollback" and not result.rollback_safe:
                return Result(code="recovery_required", binding=target.binding)
            if adapter.affects_connectivity and body.operation in RISKY and not result.independent_recovery:
                return Result(code="recovery_required", binding=target.binding)
            # Recheck physical identity just before the reviewed mutation.
            rechecked = bind(body, adapter, device)
            if rechecked is None or rechecked.binding != target.binding:
                return Result(code="target_changed")
            # A duplicate delivery after a crash/timeout is never blindly replayed.
            receipt = CACHE / f"extension-{body.job_id}-{body.operation}.attempt"
            if receipt.exists() and (receipt.is_symlink() or not result.safe_to_retry):
                return Result(code="recovery_required", binding=target.binding)
            if not receipt.exists():
                with receipt.open("x") as marker:
                    marker.write(target.binding + "\n")
                    marker.flush()
                    import os
                    os.fsync(marker.fileno())
            elif receipt.read_text().strip() != target.binding:
                return Result(code="target_changed")
            applied = adapter.apply(body, rechecked)
            applied.binding = target.binding
            return applied
    except BlockingIOError:
        return Result(code="busy")
    except Gate:
        return Result(code="target_changed")
    except (ValueError, OSError, subprocess.SubprocessError):
        return Result(code="outcome_unknown")


async def execute(body: Request) -> Result:
    adapter = ADAPTERS.get(body.extension_id)
    if adapter is None:
        return Result(code="unsupported")
    try:
        device = await get_container().devices.get(body.device_id)
    except (HTTPException, ServiceError):
        return Result(code="offline")
    # The thread owns the shared deployment lock until its bounded operation ends,
    # even if Core's HTTP request times out or is canceled.
    return await asyncio.to_thread(perform, body, adapter, device)


# Reviewed Android assisted adapter, not a general provider command runner.
from .tailscale_extension import TailscaleAdapter

ADAPTERS["tailscale"] = TailscaleAdapter()

from .stream_extension import StreamAdapter

ADAPTERS["stream"] = StreamAdapter()

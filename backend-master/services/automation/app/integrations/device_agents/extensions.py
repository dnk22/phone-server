"""Closed extension executor. Only reviewed adapter implementations may mutate."""
import asyncio
import fcntl
import hashlib
import re
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal, Protocol
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr

from app.core.config import get_settings
from app.core.errors import ServiceError
from app.dependencies import get_container
from app.integrations.provisioning.artifacts import CACHE, ROOT
from app.integrations.provisioning.target import Gate, Target

ID = r"^[a-z][a-z0-9-]{0,39}$"
DIGEST = r"^[0-9a-f]{64}$"
Action = Literal["status", "setup", "configure", "update", "uninstall", "rollback", "start",
                 "stop", "restart", "enable", "disable"]
RISKY = {"configure", "update", "uninstall", "rollback", "stop", "restart", "disable"}


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    device_id: str = Field(pattern=r"^device-[a-f0-9]{20}$")
    extension_id: str = Field(pattern=ID)
    release: str = Field(pattern=DIGEST)
    operation: Action
    phase: Literal["inspect", "apply"]
    expected_agent: UUID | None = None
    binding: str | None = Field(None, pattern=DIGEST)
    job_id: UUID | None = None
    baseline_version: str | None = Field(None, pattern=r"^[0-9]+\.[0-9]+\.[0-9]+(?:-[a-z0-9.-]+)?$", max_length=40)
    config: dict[str, StrictBool | StrictInt | StrictStr] = Field(default_factory=dict, max_length=16)


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    installed: bool | None = None
    version: str | None = Field(None, pattern=r"^[0-9]+\.[0-9]+\.[0-9]+(?:-[a-z0-9.-]+)?$", max_length=40)
    enabled: bool | None = None
    configured: bool | None = None
    running: bool | None = None
    health: Literal["healthy", "unhealthy", "unknown"] = "unknown"
    readiness: Literal["ready", "unavailable", "unknown"] = "unknown"
    observed_at: datetime | None = None

    def fresh(self):
        return self.observed_at is not None and self.observed_at.tzinfo is not None and -5 <= (
            datetime.now(UTC) - self.observed_at).total_seconds() <= 30


class Result(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    code: Literal["ready", "offline", "unsupported", "artifact_mismatch", "target_changed",
                  "dependency_missing", "waiting_for_user", "recovery_required", "busy",
                  "operation_failed", "outcome_unknown"]
    binding: str | None = Field(None, pattern=DIGEST)
    observation: Observation = Field(default_factory=Observation)
    desired: bool = False
    safe_to_retry: bool = False
    rollback_safe: bool = False
    independent_recovery: bool = False
    manual_step: str | None = Field(None, pattern=ID)


@dataclass(frozen=True)
class BoundTarget:
    device_id: str
    mode: Literal["usb", "agent"]
    binding: str
    usb: Target | None
    agent_id: str | None


class Adapter(Protocol):
    release: str
    target_modes: frozenset[str]
    operations: frozenset[str]
    affects_connectivity: bool
    artifacts: tuple[tuple[str, str], ...]

    def validate(self, body: Request, target: BoundTarget) -> None:
        """Validate platform, reviewed typed config and operation/dependencies."""

    def inspect(self, body: Request, target: BoundTarget) -> Result:
        """Read-only, fresh observation, including proof for retry/recovery."""

    def apply(self, body: Request, target: BoundTarget) -> Result:
        """Bounded, fixed operation including native lifecycle or rollback."""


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
        return BoundTarget(body.device_id, "usb", binding, usb, expected)
    if actual is not None and "agent" in adapter.target_modes:
        binding = hashlib.sha256(f"agent:{body.device_id}:{actual}".encode()).hexdigest()
        return BoundTarget(body.device_id, "agent", binding, None, actual)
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

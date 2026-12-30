"""Typed request, observation and fixed adapter interface."""
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr
from app.integrations.provisioning.target import Target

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
    agent: object | None = None
    device: object | None = None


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

"""Public typed status and narrow executor result, independent of presence."""
from datetime import UTC, datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from .extension_catalog import DIGEST, VERSION, ID

Reason = Literal["ready", "offline", "unsupported", "artifact_mismatch", "target_changed",
                 "dependency_missing", "waiting_for_user", "recovery_required", "busy",
                 "operation_failed", "outcome_unknown"]


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    installed: bool | None = None
    version: str | None = Field(None, pattern=VERSION, max_length=40)
    enabled: bool | None = None
    configured: bool | None = None
    running: bool | None = None
    health: Literal["healthy", "unhealthy", "unknown"] = "unknown"
    readiness: Literal["ready", "unavailable", "unknown"] = "unknown"
    observed_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def coherence(self):
        if self.installed is not True and (self.version is not None or self.running is True
                                           or self.enabled is True or self.configured is True):
            raise ValueError("Unobserved installation cannot be running")
        return self

    def fresh(self):
        return self.observed_at is not None and -5 <= (datetime.now(UTC) - self.observed_at).total_seconds() <= 30


class ExecutorResult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    code: Reason
    binding: str | None = Field(None, pattern=DIGEST)
    observation: Observation = Field(default_factory=Observation)
    desired: bool = False
    safe_to_retry: bool = False
    rollback_safe: bool = False
    independent_recovery: bool = False
    manual_step: str | None = Field(None, pattern=ID)


def validated_result(raw, manifest):
    # JSON-mode validation accepts ISO timestamp from an authenticated service.
    import json
    result = ExecutorResult.model_validate_json(json.dumps(raw))
    if not result.observation.fresh():
        result.observation = Observation()
        result.desired = result.safe_to_retry = result.rollback_safe = result.independent_recovery = False
    if manifest.kind == "setup-only" and result.observation.running is not None:
        raise ValueError("Setup-only extension cannot report running")
    if result.manual_step is not None and result.manual_step not in manifest.manual_steps:
        raise ValueError("Unknown manual instruction")
    return result

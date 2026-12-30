"""Read-only assisted capability; no installation or mutable action."""
from datetime import UTC, datetime

from .extension_types import Observation, Result
from app.integrations.provisioning.target import Gate


class StreamAdapter:
    release = "05284d55e1c8218d3bc9ec703d1b8f4ec7ba16aa22644fc94d425a0662be5fbd"
    artifacts = (("README.md", "1781e2f4460d252a1e5f0cf559406604726e4cf5318cc18e9269987512ec0857"),)
    target_modes = frozenset(("usb", "agent"))
    operations = frozenset(("setup",))
    affects_connectivity = False

    def validate(self, body, target):
        if body.config:
            raise Gate("No configurable command arguments")

    def inspect(self, body, target):
        # USB binding already performed a fresh, authorized physical check.
        ready = bool(target.usb or (target.device and target.device.stream_available))
        observation = Observation(readiness="ready" if ready else "unavailable",
                                  observed_at=datetime.now(UTC))
        if ready:
            return Result(code="ready", observation=observation, desired=body.operation == "setup")
        if body.operation == "setup":
            return Result(code="waiting_for_user", observation=observation, manual_step="authorize")
        return Result(code="ready", observation=observation)

    def apply(self, body, target):
        return self.inspect(body, target)

"""Official Android app assisted lifecycle; no provider account mutation."""
import re
import subprocess
from datetime import UTC, datetime

from app.application.devices.lan import verified_ssh_at
from app.application.devices.overlay import authorized_peer
from app.integrations.provisioning.target import Gate

from .extension_types import Observation, Result

PACKAGE = "com.tailscale.ipn"


def package_state(usb):
    usb.check()
    sdk = usb.cmd("shell", "getprop", "ro.build.version.sdk", timeout=5)
    if not sdk.isdecimal() or int(sdk) < 26:
        return None, None, False
    packages = usb.cmd("shell", "pm", "list", "packages", PACKAGE, timeout=5)
    rows = [line for line in packages.splitlines() if line.strip()]
    if any(not re.fullmatch(r"package:[A-Za-z0-9_.]+", line) for line in rows):
        raise ValueError("Package observation unavailable")
    if f"package:{PACKAGE}" not in rows:
        return False, None, True
    details = usb.cmd("shell", "dumpsys", "package", PACKAGE, timeout=5)
    versions = set(re.findall(r"(?m)^\s*versionName=([0-9]+\.[0-9]+\.[0-9]+)\s*$", details))
    return True, next(iter(versions)) if len(versions) == 1 else None, True


def recovery(usb):
    try:
        # Existing fixed USB ADB forward, strict pinned key-only SSH.
        with usb.forward(18022) as port:
            return verified_ssh_at(usb.device_id, "127.0.0.1", "127.0.0.1", int(port))
    except (Gate, OSError, ValueError, subprocess.SubprocessError):
        return False


def live_overlay(target):
    agent = target.agent
    if not agent or not agent.fresh() or agent.agent_id != target.agent_id:
        return False
    net = agent.network
    if net.management_route != "tailscale" or not net.overlay_verified or not net.master_observed_peer or not net.overlay_master_ip:
        return False
    # Fresh provider status, not merely cached presence.
    return bool(authorized_peer(target.device_id, target.agent_id, net.master_observed_peer, net.overlay_master_ip))


def newer(version, baseline):
    if not version or not baseline:
        return False
    if not all(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", x) for x in (version, baseline)):
        return False
    return tuple(map(int, version.split("."))) > tuple(map(int, baseline.split(".")))


class TailscaleAdapter:
    target_modes = frozenset({"usb", "agent"})
    operations = frozenset({"setup", "update", "uninstall"})
    affects_connectivity = True

    def validate(self, body, target):
        if body.config:
            raise ValueError("No provider parameters accepted")

    def inspect(self, body, target):
        installed, version, supported = (package_state(target.usb) if target.usb else (None, None, True))
        if not supported:
            return Result(code="unsupported")
        # No provider status can prove native package installation remotely.
        ready = live_overlay(target)
        observation = Observation(installed=installed, version=version, configured=True if installed and ready else None,
                                  health="healthy" if ready and installed is not False else "unknown",
                                  readiness="ready" if ready and installed is not False else "unavailable",
                                  observed_at=datetime.now(UTC))
        if body.operation == "status":
            return Result(code="ready", observation=observation)
        # Lifecycle is assisted only from a physically verified enrolled node.
        if not target.usb or not target.agent_id:
            return Result(code="unsupported", observation=observation)

        def waiting(step, recovered=False):
            return Result(code="waiting_for_user", observation=observation, manual_step=step,
                          independent_recovery=recovered)

        if body.operation == "setup":
            if installed and ready:
                return Result(code="ready", observation=observation, desired=True)
            return waiting("bind" if installed else "install")

        # No instruction to update/remove unless independent USB SSH is verified.
        if body.operation in ("update", "uninstall"):
            if body.operation == "uninstall" and installed is False:
                return Result(code="ready", observation=observation, desired=True)
            if not recovery(target.usb):
                return waiting("recovery")
            if body.operation == "uninstall":
                return waiting("remove", True)
            if installed is not True or version is None:
                return waiting("version", True)
            if newer(version, body.baseline_version) and ready:
                return Result(code="ready", observation=observation, desired=True, independent_recovery=True)
            if newer(version, body.baseline_version):
                return waiting("bind", True)
            return waiting("update", True)
        return Result(code="unsupported", observation=observation)

    def apply(self, body, target):
        # No automated installation/uninstallation, no provider keys or commands.
        # A reviewed instruction and a later independent re-inspection are all
        # this Android adapter is allowed to perform.
        return self.inspect(body, target)

    release = "de2775874d346555922426f5ecda290e4c4119da2239b2c59cf6e0a494b5fee2"
    artifacts = (("README.md", "f7c6585025152c8863962c97cbe3695f612ea199ab090cc355da78bf0ccaf6bf"),)

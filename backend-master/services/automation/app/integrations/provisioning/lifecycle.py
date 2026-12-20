"""Only reviewed releases and fixed Termux maintenance entry points."""

import hashlib
import json
import re
import subprocess

from .artifacts import INSTALLER, ROOT, bundle
from .native import CHECK, STAGE, VERIFY
from .target import Gate

CURRENT = """
test -L ~/server/agent
test -s ~/server/state/install.manifest
test -s ~/server/config/agent.env
test -s ~/server/state/identity.json
test -s ~/server/authorized_keys
test -s ~/server/sshd_config
test -f ~/server/agent/.complete
sv status sshd | grep -q '^run:'
"""
REMOVED = """
test ! -e "$SVDIR/device-agent"
test ! -L ~/server/agent
test ! -e ~/server/state/install.manifest
test -s ~/server/state/identity.json
sv status sshd | grep -q '^run:'
"""
HERE = "deploy/device-agent/termux/"


def current_id():
    # The existing install.sh hashes sorted GNU sha256sum lines plus requirements.
    sources = json.loads((INSTALLER / "sources.json").read_text())
    lines = "".join(
        f"{sources[path]}  {path.removeprefix('device-agent/')}\n"
        for path in sorted(sources)
        if path.startswith("device-agent/app/") and path.endswith(".py")
    )
    return hashlib.sha256(
        lines.encode() + (ROOT / "device-agent/requirements.txt").read_bytes()
    ).hexdigest()[:16]


def identity(device_id):
    if not re.fullmatch(r"device-[0-9a-f]{20}", device_id):
        raise Gate("Invalid device identity")
    return (
        """python -c 'import json,sys
with open(sys.argv[1]) as f:
    d=json.load(f)
sys.exit(0 if d.get("device_id")==sys.argv[2] and d.get("credential") else 1)' ~/server/state/identity.json """
        + device_id
        + "\n"
    )


def rollback_check(previous):
    if not re.fullmatch(r"[0-9a-f]{16}", previous):
        raise Gate("No verified previous release")
    return f"""
old="$HOME/server/releases/{previous}"
test "$(cat ~/server/state/previous)" = "$old"
test ! -L "$old"
test -f "$old/.complete"
test "$(readlink ~/server/agent)" != "$old"
(cd "$old"
 test -f requirements.txt
 test "$(find app -name '*.py' -type f -print0 | sort -z | xargs -0 sha256sum | cat - requirements.txt | sha256sum | cut -c1-16)" = "{previous}"
 source ~/server/config/agent.env
 .venv/bin/python -c 'import app.main; app.main.Settings.load().tls()')
"""


def repair_via_bootstrap(target, body):
    """USB recovery: repair install.sh over the temporary bootstrap SSH
    (18023) when the managed SSH on 18022 is broken. Only CHECK + identity
    are required; a healthy Agent/SSH is not a prerequisite for repairing
    those same components."""
    import subprocess

    try:
        target.ssh(18023, CHECK + identity(target.device_id))
    except subprocess.CalledProcessError as exc:
        raise Gate(
            "Managed SSH unavailable and bootstrap SSH not verified. "
            "Run the manual Termux setup from the deployment gate, then retry"
        ) from exc
    if body.phase not in ("inspect", "apply"):
        raise Gate("Invalid lifecycle phase")
    if body.phase == "inspect":
        return {"ready": True}
    command = (
        CHECK
        + identity(target.device_id)
        + STAGE
        + "export PLUGINS_VERIFIED=yes\nbash "
        + HERE
        + "install.sh\n"
        + f'test "$(basename "$(readlink ~/server/agent)")" = "{current_id()}"\n'
    )
    target.ssh(18023, command, bundle(body.release))
    return {"message": "Repaired managed installation via bootstrap SSH"}


def maintain(target, body):
    operation = body.operation
    if operation == "repair":
        try:
            return _maintain(target, body)
        except subprocess.CalledProcessError:
            return repair_via_bootstrap(target, body)
    return _maintain(target, body)


def _maintain(target, body):
    operation = body.operation
    base = CHECK + identity(target.device_id)
    managed = base + CURRENT
    if body.phase == "verify":
        target.ssh(
            18022, base + REMOVED if operation == "uninstall" else managed + VERIFY
        )
        return {
            "verified": True,
            "message": "Verified managed state and key-only SSH recovery",
        }
    if body.phase == "packages":
        target.ssh(18022, managed)
        return {
            "skipped": True,
            "message": "Verified existing native packages and enrolled identity",
        }
    if body.phase not in ("inspect", "apply"):
        raise Gate("Invalid lifecycle phase")
    if operation == "uninstall":
        try:
            target.ssh(18022, base + REMOVED)
            return {
                "skipped": True,
                "message": "Agent already quarantined. SSH retained",
            }
        except subprocess.CalledProcessError:
            pass
    current = target.ssh(18022, managed + 'basename "$(readlink ~/server/agent)"')
    if not re.fullmatch("[0-9a-f]{16}", current):
        raise Gate("Unrecognized active release")
    command = managed
    if operation == "rollback":
        previous = target.ssh(
            18022, managed + 'basename "$(cat ~/server/state/previous)"'
        )
        if previous == current:
            raise Gate("Previous release already active")
        command += rollback_check(previous)
        target.ssh(18022, command)
    elif operation == "repair":
        if current != current_id():
            raise Gate("Repair requires the matching reviewed release")
        try:
            target.ssh(
                18022,
                managed
                + VERIFY
                + "test -x ~/server/bootstrap.sh && test -x ~/bin/server-status",
            )
            return {
                "skipped": True,
                "message": "Managed files and services verified. No repair needed",
            }
        except subprocess.CalledProcessError:
            pass
    elif operation == "update" and current == current_id():
        target.ssh(18022, managed + VERIFY)
        return {"skipped": True, "message": "Reviewed release already active"}
    if body.phase == "inspect":
        return {"ready": True}
    script = {
        "repair": "install",
        "rollback": "rollback",
        "uninstall": "uninstall",
        "update": "update",
    }[operation]
    command += STAGE + f"export PLUGINS_VERIFIED=yes\nbash {HERE}{script}.sh\n"
    if operation in ("repair", "update"):
        command += "install -m 600 device-agent/requirements.txt ~/server/agent/requirements.txt\n"
        command += (
            f'test "$(basename "$(readlink ~/server/agent)")" = "{current_id()}"\n'
        )
    target.ssh(18022, command, bundle(body.release))
    return {"message": "Applied verified " + operation}

import shlex
from urllib.parse import urlsplit

from app.core.config import get_settings

from .artifacts import bundle
from .target import Gate

CHECK = """
set -eu
umask 077
test "$PREFIX" = /data/data/com.termux/files/usr
test "$(id -u)" != 0
export SVDIR="$PREFIX/var/service"
for cmd in python sshd sv service-daemon termux-wake-lock flock; do command -v "$cmd" >/dev/null; done
python -c 'import sys, ssl, venv; assert sys.version_info >= (3,11)'
"""
# Fresh, partial (bootstrap SSH up, install interrupted) and managed
# (install.manifest / identity present) profiles may resume. Only a foreign
# ~/server with no managed marker, or a symlinked root, is rejected.
# install.sh itself is idempotent and backs up owned files before replacing.
RESUMABLE = """
test ! -L "$HOME/server"
test ! -e "$SVDIR/device-agent" || test -s "$HOME/server/state/install.manifest"
if test -e "$HOME/server" && test ! -e "$HOME/server/state/install.manifest" && test ! -e "$HOME/server/state/identity.json" && test ! -e "$HOME/server/config/agent.env"; then exit 2; fi
if test -e "$SVDIR/sshd/run" && test ! -e "$HOME/server/state/install.manifest"; then
  test -f "$SVDIR/sshd/down"
  test ! -L "$SVDIR/sshd/run"
  dpkg-query -S "$SVDIR/sshd/run" | grep -q '^openssh:'
fi
"""
STAGE = """
work=$(mktemp -d "$HOME/.phone-stage.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
tar xf -
"""
CONFIG = """
mkdir -m 700 "$HOME/server" "$HOME/server/config"
install -m 600 enrollment master.crt operator.pub "$HOME/server/config/"
if test -f master-profile.json; then
  test ! -L "$HOME/server/config/master-profile.json"
  if test -e "$HOME/server/config/master-profile.json"; then
    cmp -s master-profile.json "$HOME/server/config/master-profile.json"
  else
    install -m 600 master-profile.json "$HOME/server/config/"
  fi
fi
export ADOPT_DISABLED_SSH=yes PLUGINS_VERIFIED=yes SSH_PORT=18022 AGENT_ROOT_TELEMETRY=false
bash deploy/device-agent/termux/install.sh
install -m 600 device-agent/requirements.txt ~/server/agent/requirements.txt
"""
VERIFY = """
test -x ~/.termux/boot/10-home-server
test -x ~/.shortcuts/'Restart SSH'
test -x ~/.shortcuts/'Server Status'
test -s ~/server/state/install.manifest
test -f ~/server/agent/.complete
sv status sshd | grep -q '^run:'
sv status device-agent | grep -q '^run:'
sshd -T -f ~/server/sshd_config | grep -Fxiq 'authenticationmethods publickey'
"""


def origin():
    url = get_settings().PHONE_MASTER_URL
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.port != 8443
    ):
        raise Gate("Configure PHONE_MASTER_URL for the reviewed TLS ingress")
    return shlex.quote(url)


def execute(target, body):
    if body.operation != "install":
        from .lifecycle import maintain

        return maintain(target, body)
    if body.phase == "verify":
        target.ssh(18022, CHECK + VERIFY)
        return {
            "verified": True,
            "message": "Verified key-only SSH, services, boot, telemetry and Agent",
        }
    if body.phase == "inspect":
        import subprocess

        try:
            target.ssh(18022, CHECK + VERIFY)
            return {
                "skipped": True,
                "message": "Local installation verified. Checking enrolled identity",
            }
        except subprocess.CalledProcessError:
            pass
    if body.phase in ("packages", "inspect"):
        origin()
        target.ssh(18023, CHECK + RESUMABLE)
        return {
            "ready": True,
            "message": "Verified native Termux packages, SSH key and resumable profile",
        }
    if body.phase != "apply" or not body.ticket:
        raise Gate("Verified invitation required")
    data = bundle(body.release, body.ticket.get_secret_value())
    cfg = get_settings()
    reverse = target.device_id in {x.strip() for x in cfg.PHONE_USB_REVERSE_DEVICE_IDS.split(",")}
    if (cfg.PHONE_DISCOVERY_ENABLED or reverse) and not cfg.PHONE_MASTER_PROFILE_PATH:
        raise Gate("Approved Master profile is required for discovery or USB recovery")
    settings = f"export MASTER_URL={origin()} AGENT_NAME={shlex.quote(target.model)}\n"
    settings += ("export MASTER_DISCOVERY_ENABLED=" + str(cfg.PHONE_DISCOVERY_ENABLED).lower()
                 + " MASTER_DISCOVERY_INTERFACE=" + shlex.quote(cfg.PHONE_DISCOVERY_INTERFACE)
                 + " MASTER_USB_REVERSE_ENABLED=" + str(reverse).lower() + "\n")
    target.ssh(18023, CHECK + RESUMABLE + STAGE + settings + CONFIG, data)
    target.ssh(
        18022,
        CHECK
        + VERIFY
        + """
if test -f ~/.phone-setup/pid; then
    pid=$(cat ~/.phone-setup/pid)
    if test "$(readlink /proc/$pid/exe)" = "$PREFIX/bin/sshd"; then
        kill -TERM "$pid"
    fi
fi
""",
    )
    return {"message": "Installed native release. Checking connection"}


def refresh_invitation(target, body):
    """Replace only a pending, expired invitation for an unclaimed local identity."""
    if body.operation != "install" or not body.ticket:
        raise Gate("Pending setup required")
    command = (
        CHECK
        + VERIFY
        + """
cd "$HOME/server"
test -s config/enrollment
test ! -L config/enrollment
test ! -L state/identity.json
python -c 'import json
with open("state/identity.json") as f:
    state=json.load(f)
if "credential" in state or "device_id" in state or not state.get("proof"):
    raise SystemExit(1)'
temp=$(mktemp config/.pending.XXXXXXXX)
cat > "$temp"
test "$(wc -c < "$temp")" -eq 43
mv -f "$temp" config/enrollment
"""
    )
    target.ssh(18022, command, body.ticket.get_secret_value().encode())
    return {"message": "Replaced expired invitation for pending local identity"}

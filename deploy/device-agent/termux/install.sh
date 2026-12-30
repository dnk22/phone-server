#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
umask 077
[[ "$PREFIX" == /data/data/com.termux/files/usr && "$(id -u)" != 0 ]] || exit 1
case "$(uname -m)" in aarch64|armv7l|x86_64|i686) ;; *) echo "Unsupported ABI" >&2; exit 1;; esac
here=$(cd "$(dirname "$0")" && pwd)
src="$here/../../../device-agent"
root="$HOME/server"
export SVDIR="$PREFIX/var/service" LOGDIR="$PREFIX/var/log"
[[ -x "$PREFIX/share/termux-services/svlogger" ]] || { echo "Missing svlogger" >&2; exit 1; }
for bin in python sshd ssh-keygen sv service-daemon flock termux-wake-lock; do
  command -v "$bin" >/dev/null || { echo "Missing $bin" >&2; exit 1; }
done
python -c 'import sys,ssl,venv; assert sys.version_info >= (3,11)'
for package in com.termux.boot com.termux.widget; do
  /system/bin/pm path "$package" 2>/dev/null | grep -q '^package:' || {
    [[ ${PLUGINS_VERIFIED:-} = yes ]] || { echo "Check $package via ADB and set PLUGINS_VERIFIED=yes" >&2; exit 1; }
  }
done
[[ ! -L "$root" && ! -L "$SVDIR/device-agent" ]]
mkdir -p "$root"/{config,state,backups,releases} "$HOME"/{bin,.shortcuts,.termux/boot} "$LOGDIR/sv/device-agent"
exec 8>"$root/state/install.lock"
flock -n 8
for dir in config state backups releases; do
  [[ ! -L "$root/$dir" ]]
  chmod 700 "$root/$dir"
done
if [[ -f "$SVDIR/sshd/run" ]] && ! grep -q 'server/sshd_config' "$SVDIR/sshd/run"; then
  [[ -e "$SVDIR/sshd/down" && "${ADOPT_DISABLED_SSH:-}" == yes ]] || { echo "Existing SSH service needs review" >&2; exit 1; }
fi
manifest="$root/state/install.manifest"
if [[ ! -e "$manifest" && -e "$SVDIR/device-agent" ]]; then echo "Foreign Agent service" >&2; exit 1; fi
if [[ -e "$root/agent" && ! -L "$root/agent" ]]; then echo "Foreign Agent directory" >&2; exit 1; fi
if [[ ! -s "$root/config/agent.env" ]]; then
  : "${MASTER_URL:?}" "${AGENT_NAME:?}" "${SSH_PORT:?}"
  [[ "$SSH_PORT" =~ ^[0-9]+$ && "$SSH_PORT" -gt 1023 && "$SSH_PORT" -lt 65536 ]]
  [[ -s "$root/config/enrollment" || -s "$root/state/identity.json" ]]
  printf 'export MASTER_URL=%q AGENT_NAME=%q SSH_PORT=%q AGENT_LINK=%q\n' "$MASTER_URL" "$AGENT_NAME" "$SSH_PORT" "${AGENT_LINK:-lan}" > "$root/config/agent.env"
  printf 'export MASTER_ENDPOINTS=%q\n' "${MASTER_ENDPOINTS:-}" >> "$root/config/agent.env"
  printf 'export MASTER_DISCOVERY_ENABLED=%q MASTER_DISCOVERY_INTERFACE=%q MASTER_USB_REVERSE_ENABLED=%q\n' "${MASTER_DISCOVERY_ENABLED:-false}" "${MASTER_DISCOVERY_INTERFACE:-}" "${MASTER_USB_REVERSE_ENABLED:-false}" >> "$root/config/agent.env"
  printf 'export AGENT_ROOT_TELEMETRY=%q\n' "${AGENT_ROOT_TELEMETRY:-false}" >> "$root/config/agent.env"
  if [[ -s "$root/config/master.crt" ]]; then echo 'export MASTER_CA="$HOME/server/config/master.crt"' >> "$root/config/agent.env"; fi
fi
source "$root/config/agent.env"
config="$root/sshd_config"
if [[ ! -f "$config" ]]; then
  [[ -s "$root/config/operator.pub" && ! -e "$root/authorized_keys" ]]
  ssh-keygen -lf "$root/config/operator.pub" >/dev/null
  grep -Eq '^ssh-ed25519 ' "$root/config/operator.pub"
  ssh-keygen -A
  cp "$root/config/operator.pub" "$root/authorized_keys"
  cat > "$config" <<CONF
Port $SSH_PORT
HostKey $PREFIX/etc/ssh/ssh_host_ed25519_key
AuthorizedKeysFile $root/authorized_keys
AuthenticationMethods publickey
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
AllowTcpForwarding no
X11Forwarding no
PidFile $root/sshd.pid
CONF
fi
sshd -t -f "$config"
effective=$(sshd -T -f "$config")
for setting in "port $SSH_PORT" "passwordauthentication no" "kbdinteractiveauthentication no" "permitrootlogin no" "pubkeyauthentication yes"; do
  grep -Fxiq "$setting" <<<"$effective" || { echo "Check existing SSH policy" >&2; exit 1; }
done
release=$(cd "$src" && find app -name '*.py' -type f -print0 | sort -z | xargs -0 sha256sum | cat - requirements.txt | sha256sum | cut -c1-16)
target="$root/releases/$release"
if [[ -f "$target/.complete" ]]; then
  (cd "$target" && .venv/bin/python -c 'import app.main; app.main.Settings.load().tls()')
else
  mkdir -p "$target"
  cp -R "$src/app" "$target/"
  python -m venv "$target/.venv"
  "$target/.venv/bin/python" -m pip install --disable-pip-version-check --no-index --find-links="$here/../../.." --require-hashes -r "$src/requirements.txt"
  (cd "$target" && .venv/bin/python -c 'import app.main; app.main.Settings.load().tls()')
  touch "$target/.complete"
fi
# Optional, hash-checked DNS-SD artifacts. No runtime network fetch.
if [[ "${MASTER_DISCOVERY_ENABLED:-false}" == true ]]; then
  if [[ -f "$here/../../../zeroconf-0.154.1-py3-none-any.whl" && -f "$here/../../../ifaddr-0.2.0-py3-none-any.whl" ]]; then
    "$target/.venv/bin/python" -m pip install --disable-pip-version-check --no-index --find-links="$here/../../.." --require-hashes -r "$src/requirements-discovery.txt"
  elif ! "$target/.venv/bin/python" -c 'import zeroconf, ifaddr'; then
    echo "LAN discovery optional wheels unavailable; configured routes retained" >&2
  fi
fi
backup=$(mktemp -d "$root/backups/install.XXXXXX")
if [[ ! -f "$manifest" ]]; then
  printf '%s\n' "$backup" > "$manifest"
fi
base=$(head -1 "$manifest")
put() {
  local source=$1 dest=$2
  [[ ! -L "$dest" ]] || { echo "Refusing linked file $dest" >&2; exit 1; }
  if [[ -x "$dest" ]] && cmp -s "$source" "$dest"; then return; fi
  if ! grep -Fqx "$dest" "$manifest"; then
    if [[ -f "$dest" ]]; then
      mkdir -p "$base$(dirname "$dest")"
      cp -p "$dest" "$base$dest"
    fi
    printf '%s\n' "$dest" >> "$manifest"
  fi
  if [[ -f "$dest" ]]; then mkdir -p "$backup$(dirname "$dest")"; cp -p "$dest" "$backup$dest"; fi
  install -m 700 "$source" "$dest.new"
  mv -f "$dest.new" "$dest"
}
previous=$(readlink "$root/agent" || true)
if [[ "$previous" != "$target" ]]; then
  [[ -z "$previous" ]] || printf '%s\n' "$previous" > "$root/state/previous"
  ln -sfn "$target" "$root/agent.next"
  mv -Tf "$root/agent.next" "$root/agent"
fi
for f in bootstrap.sh ssh.sh status.sh; do put "$here/$f" "$root/$f"; done
for f in server-start server-status ssh-restart; do put "$here/shortcuts/$f" "$HOME/bin/$f"; done
for f in "Restart SSH" "Server Status"; do put "$here/shortcuts/$f" "$HOME/.shortcuts/$f"; done
put "$here/boot" "$HOME/.termux/boot/10-home-server"
adopted_sshd=false
for svc in sshd device-agent; do
  mkdir -p "$SVDIR/$svc/log"
  if [[ ! -e "$SVDIR/$svc/log/run" ]]; then
    [[ ! -L "$SVDIR/$svc/log/run" ]] || { echo "Broken logger link" >&2; exit 1; }
    ln -s "$PREFIX/share/termux-services/svlogger" "$SVDIR/$svc/log/run"
  fi
  if [[ "$svc" == sshd && -f "$SVDIR/sshd/run" ]] && ! grep -q 'server/sshd_config' "$SVDIR/sshd/run"; then
    [[ -e "$SVDIR/sshd/down" && "${ADOPT_DISABLED_SSH:-}" == yes ]] || { echo "Existing SSH service needs review" >&2; exit 1; }
    put "$here/services/sshd" "$SVDIR/sshd/run"
    mv "$SVDIR/sshd/down" "$base/sshd.down"
    adopted_sshd=true
  elif [[ "$svc" != sshd || ! -f "$SVDIR/sshd/run" ]]; then put "$here/services/$svc" "$SVDIR/$svc/run"; fi
done
printf 's1000000\nn4\n' > "$LOGDIR/sv/device-agent/config"
bash "$root/bootstrap.sh" 8>&-
if [[ "$adopted_sshd" == true ]]; then
  # A running runsv retains the previous down state after the marker moves.
  # Start only the stock service that the operator explicitly adopted.
  sv -w 8 up sshd
fi
if [[ -n "$previous" && "$previous" != "$target" && ! -e "$SVDIR/device-agent/down" ]] && sv status device-agent | grep -q '^run:'; then
  sv -w 10 restart device-agent
fi
sv status device-agent sshd
printf 'Release %s backup %s\n' "$release" "$backup"

#!/data/data/com.termux/files/usr/bin/bash
set -eu
umask 077
export SVDIR="$PREFIX/var/service" LOGDIR="$PREFIX/var/log"
mkdir -p "$PREFIX/var/run" "$LOGDIR/sv"
exec 9>"$PREFIX/var/run/home-server-bootstrap.lock"
flock -w 10 9
supervised() {
  local pid
  pid="$(cat "$PREFIX/var/run/service-daemon.pid" 2>/dev/null)" || return 1
  [[ "$pid" =~ ^[0-9]+$ ]] && [[ "$(readlink "/proc/$pid/exe")" = "$PREFIX/bin/runsvdir" ]]
}
if ! supervised; then service-daemon start 9>&-; fi
services=(sshd)
if [[ -f "$SVDIR/device-agent/run" ]]; then services+=(device-agent); fi
for attempt in {1..40}; do
  # Do not force a deliberately disabled or down service up.
  if supervised && sv status "${services[@]}" >/dev/null 2>&1; then exit 0; fi
  sleep 0.25
done
echo 'Check runit with server-status' >&2
exit 1

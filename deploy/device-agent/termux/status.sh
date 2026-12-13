#!/data/data/com.termux/files/usr/bin/bash
export SVDIR="$PREFIX/var/service"
echo "Server Status"
uptime
df -h "$HOME"
pid=$(cat "$PREFIX/var/run/service-daemon.pid" 2>/dev/null)
if [[ "$pid" =~ ^[0-9]+$ ]] && [[ "$(readlink "/proc/$pid/exe")" = "$PREFIX/bin/runsvdir" ]]; then
  echo "runit running ($pid)"
else
  echo "runit unavailable"
fi
for service in device-agent sshd; do
  [[ ! -e "$SVDIR/$service/down" ]] || echo "$service disabled"
  sv status "$service"
done
port=$(awk 'tolower($1)=="port"{print $2;exit}' "$HOME/server/sshd_config")
ssh-keyscan -T 2 -p "$port" -t ed25519 127.0.0.1 2>/dev/null | grep -q ' ssh-ed25519 ' && echo "SSH ready ($port)" || echo "SSH unavailable"

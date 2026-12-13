#!/data/data/com.termux/files/usr/bin/bash
set -eu
export SVDIR="$PREFIX/var/service"
config="$HOME/server/sshd_config"
sshd -t -f "$config"
bash "$HOME/server/bootstrap.sh"
sv -w 8 restart sshd
port=$(awk 'tolower($1)=="port"{print $2;exit}' "$config")
for i in {1..5}; do
  if ssh-keyscan -T 1 -p "$port" -t ed25519 127.0.0.1 2>/dev/null | grep -q ' ssh-ed25519 '; then
    echo "SSH ready ($port)"
    exit 0
  fi
  sleep 1
done
echo "SSH unavailable" >&2
exit 1

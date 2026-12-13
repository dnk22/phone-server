#!/data/data/com.termux/files/usr/bin/bash
set -eu
root="$HOME/server"
exec 8>"$root/state/install.lock"
flock -n 8
old=$(cat "$root/state/previous")
[[ "$old" == "$root"/releases/* && -f "$old/.complete" ]]
ln -sfn "$old" "$root/agent.next"
mv -Tf "$root/agent.next" "$root/agent"
service="$PREFIX/var/service/device-agent"
if [[ ! -f "$service/down" ]] && sv status "$service" | grep -q '^run:'; then
  sv -w 10 restart "$service"
fi

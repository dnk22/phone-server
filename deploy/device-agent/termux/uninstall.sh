#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
root="$HOME/server"
manifest="$root/state/install.manifest"
exec 8>"$root/state/install.lock"
flock -n 8
base=$(head -1 "$manifest")
[[ "$base" == "$root"/backups/install.* && -d "$base" ]]
export SVDIR="$PREFIX/var/service"
# Quarantine managed paths. Preserve SSH and identity unless separately handled.
sv -w 10 down device-agent
dest=$(mktemp -d "$root/backups/uninstalled.XXXXXX")
while IFS= read -r path; do
  case "$path" in
    "$SVDIR/sshd/run") continue;;
    "$HOME/bin/"*|"$HOME/.shortcuts/"*|"$HOME/.termux/boot/10-home-server"|"$root/"*.sh|"$SVDIR/device-agent/run") ;;
    *) exit 1;;
  esac
  [[ "$path" != *..* && ! -L "$path" ]]
  # Keep helpers needed for SSH boot and local recovery if there is no original.
  if [[ "$path" != "$SVDIR/device-agent/run" && ! -f "$base$path" ]]; then continue; fi
  mkdir -p "$dest$(dirname "$path")"
  if [[ -f "$path" ]]; then mv "$path" "$dest$path"; fi
  if [[ -f "$base$path" ]]; then cp -p "$base$path" "$path"; fi
done < <(tail -n +2 "$manifest")
mv "$SVDIR/device-agent" "$dest/service"
sv -w 10 exit "$dest/service" 2>/dev/null || true
mv "$root/agent" "$manifest" "$dest/"
echo "Agent removed; SSH, credentials, releases and rollback files retained privately at $root"

#!/data/data/com.termux/files/usr/bin/bash
set -eu
test -s "$HOME/server/state/install.manifest"
exec bash "$(dirname "$0")/install.sh"

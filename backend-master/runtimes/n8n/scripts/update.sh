#!/bin/sh
set -eu

RUNTIME_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

command -v node >/dev/null 2>&1 || {
  echo "Node.js is required to update the n8n runtime." >&2
  exit 1
}
command -v npm >/dev/null 2>&1 || {
  echo "npm is required to update the n8n runtime." >&2
  exit 1
}

cd "$RUNTIME_DIR"
exec npm install

#!/bin/sh
set -eu

RUNTIME_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

command -v node >/dev/null 2>&1 || {
  echo "Node.js is required to run the n8n runtime." >&2
  exit 1
}
command -v npm >/dev/null 2>&1 || {
  echo "npm is required to run the n8n runtime." >&2
  exit 1
}

if [ ! -x "$RUNTIME_DIR/node_modules/.bin/n8n" ]; then
  echo "n8n is not installed. Run make n8n-install first." >&2
  exit 1
fi

set -a
if [ -f "$RUNTIME_DIR/.env" ]; then
  # shellcheck disable=SC1091
  . "$RUNTIME_DIR/.env"
fi
: "${N8N_USER_FOLDER:=$RUNTIME_DIR/../../data/n8n}"
: "${N8N_LISTEN_ADDRESS:=0.0.0.0}"
: "${DB_SQLITE_POOL_SIZE:=2}"
: "${N8N_BLOCK_ENV_ACCESS_IN_NODE:=true}"
: "${N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS:=true}"
case "$N8N_USER_FOLDER" in
  /*) ;;
  *) N8N_USER_FOLDER="$RUNTIME_DIR/$N8N_USER_FOLDER" ;;
esac
export N8N_USER_FOLDER N8N_LISTEN_ADDRESS DB_SQLITE_POOL_SIZE
export N8N_BLOCK_ENV_ACCESS_IN_NODE N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS
set +a

mkdir -p "$N8N_USER_FOLDER"
cd "$RUNTIME_DIR"

exec npm run start

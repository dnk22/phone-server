#!/bin/sh
set -eu

RUNTIME_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
COMFYUI_DIR="$RUNTIME_DIR/ComfyUI"
DATA_DIR="$RUNTIME_DIR/../../data/comfyui"
: "${COMFYUI_HOST:=0.0.0.0}"
: "${COMFYUI_PORT:=8188}"

if [ ! -x "$COMFYUI_DIR/.venv/bin/python" ]; then
  echo "ComfyUI is not installed. Run make comfyui-install first." >&2
  exit 1
fi

mkdir -p "$DATA_DIR/input" "$DATA_DIR/output" "$DATA_DIR/user"

cd "$COMFYUI_DIR"
exec .venv/bin/python main.py \
  --listen "$COMFYUI_HOST" \
  --port "$COMFYUI_PORT" \
  --input-directory ../../../data/comfyui/input \
  --output-directory ../../../data/comfyui/output \
  --user-directory ../../../data/comfyui/user \
  --database-url "sqlite:///$DATA_DIR/user/comfyui.db"

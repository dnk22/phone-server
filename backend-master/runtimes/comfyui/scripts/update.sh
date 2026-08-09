#!/bin/sh
set -eu

RUNTIME_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
COMFYUI_DIR="$RUNTIME_DIR/ComfyUI"

if [ ! -d "$COMFYUI_DIR/.git" ]; then
  echo "ComfyUI is not installed. Run make comfyui-install first." >&2
  exit 1
fi

git -C "$COMFYUI_DIR" pull --ff-only
"$COMFYUI_DIR/.venv/bin/python" -m pip install -r "$COMFYUI_DIR/requirements.txt"

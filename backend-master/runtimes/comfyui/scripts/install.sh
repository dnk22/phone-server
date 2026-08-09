#!/bin/sh
set -eu

RUNTIME_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
COMFYUI_DIR="$RUNTIME_DIR/ComfyUI"

if [ ! -d "$COMFYUI_DIR/.git" ]; then
  git clone https://github.com/comfyanonymous/ComfyUI.git "$COMFYUI_DIR"
fi

python3 -m venv "$COMFYUI_DIR/.venv"
"$COMFYUI_DIR/.venv/bin/python" -m pip install --upgrade pip
"$COMFYUI_DIR/.venv/bin/python" -m pip install -r "$COMFYUI_DIR/requirements.txt"

if [ ! -f "$COMFYUI_DIR/extra_model_paths.yaml" ]; then
  cp "$RUNTIME_DIR/config/extra_model_paths.yaml.example" \
    "$COMFYUI_DIR/extra_model_paths.yaml"
fi

#!/bin/sh
set -eu

RUNTIME_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
COMFYUI_DIR="$RUNTIME_DIR/ComfyUI"
COMFYUI_REPOSITORY=${COMFYUI_REPOSITORY:-https://github.com/Comfy-Org/ComfyUI.git}
COMFYUI_PYTHON_VERSION=${COMFYUI_PYTHON_VERSION:-3.13}

find_uv() {
  if command -v uv >/dev/null 2>&1; then
    command -v uv
    return
  fi

  if [ -x "${HOME:-}/.local/bin/uv" ]; then
    printf '%s\n' "$HOME/.local/bin/uv"
    return
  fi

  echo "uv is required to install ComfyUI. See https://docs.astral.sh/uv/." >&2
  exit 1
}

UV_BIN=$(find_uv)

if [ ! -d "$COMFYUI_DIR/.git" ]; then
  git clone --branch master --single-branch "$COMFYUI_REPOSITORY" "$COMFYUI_DIR"
else
  if [ -n "$(git -C "$COMFYUI_DIR" status --porcelain --untracked-files=no)" ]; then
    echo "ComfyUI has local tracked changes; commit or discard them before updating." >&2
    exit 1
  fi

  current_branch=$(git -C "$COMFYUI_DIR" symbolic-ref --quiet --short HEAD || true)
  if [ "$current_branch" != "master" ]; then
    echo "ComfyUI must be on the master branch (current: ${current_branch:-detached})." >&2
    exit 1
  fi

  git -C "$COMFYUI_DIR" fetch origin master
  git -C "$COMFYUI_DIR" merge --ff-only origin/master
fi

"$UV_BIN" python install "$COMFYUI_PYTHON_VERSION"
PYTHON_BIN=$("$UV_BIN" python find "$COMFYUI_PYTHON_VERSION")
PYTHON_VERSION=$("$PYTHON_BIN" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')

VENV_PYTHON="$COMFYUI_DIR/.venv/bin/python"
VENV_VERSION=""
if [ -x "$VENV_PYTHON" ]; then
  VENV_VERSION=$("$VENV_PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || true)
fi

if [ "$VENV_VERSION" != "$PYTHON_VERSION" ]; then
  echo "Creating ComfyUI virtual environment with Python $PYTHON_VERSION..."
  "$UV_BIN" venv --clear --python "$PYTHON_BIN" "$COMFYUI_DIR/.venv"
fi

"$UV_BIN" pip install \
  --python "$VENV_PYTHON" \
  --requirements "$COMFYUI_DIR/requirements.txt"

if [ ! -f "$COMFYUI_DIR/extra_model_paths.yaml" ]; then
  cp "$RUNTIME_DIR/config/extra_model_paths.yaml.example" \
    "$COMFYUI_DIR/extra_model_paths.yaml"
fi

COMFYUI_VERSION=$(sed -n 's/^version = "\([^"]*\)"/\1/p' "$COMFYUI_DIR/pyproject.toml" | head -n 1)
COMFYUI_REVISION=$(git -C "$COMFYUI_DIR" rev-parse --short HEAD)
echo "ComfyUI ${COMFYUI_VERSION:-unknown} ($COMFYUI_REVISION) is installed with Python $PYTHON_VERSION."

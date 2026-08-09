# ComfyUI Runtime

ComfyUI runs as a separate local Python server and is not installed in the Core
FastAPI virtual environment.

## Prerequisites

- Git
- `uv` (the installer also detects it at `~/.local/bin/uv`)
- Platform-specific PyTorch/GPU prerequisites when acceleration is required

## Commands

From the repository root:

```sh
make comfyui-install
make comfyui-start
make comfyui-update
```

The editor is available at <http://localhost:8188>. The installer clones
upstream into the ignored `backend-master/runtimes/comfyui/ComfyUI` directory
and creates its own Python 3.13 virtual environment there. Every install/update
fast-forwards to the latest upstream `master` revision and refreshes Python
dependencies. Set `COMFYUI_PYTHON_VERSION` to use another supported Python
version, for example:

```sh
COMFYUI_PYTHON_VERSION=3.12 make comfyui-install
```

Shared models live under `backend-master/data/models`. Inputs, outputs, and user
state, including the SQLite database, live under
`backend-master/data/comfyui`. Project custom nodes can be developed in
`custom_nodes` and linked or copied into the runtime in a later phase.

This phase does not submit prompts, read history, open WebSockets, execute
workflows through Core API, or install heavy custom nodes/models.

# n8n Runtime

n8n runs as an independent local Node.js process. The CLI is installed as a
dependency of this runtime; no global n8n installation is required.

## Requirements

- Node.js `>=22.22`
- npm

## Install

From the repository root:

```sh
make n8n-install
```

Or directly:

```sh
cd backend-master/runtimes/n8n
npm install
```

The install script uses `npm ci` once `package-lock.json` exists.

## Run

```sh
make n8n-start
```

The canonical runtime command is `npm run start` from this directory. It runs
in the foreground; press `Ctrl+C` to stop it. The editor is available at
<http://localhost:5678>.

Copy `.env.example` to `.env` to override local settings. `start.sh` loads this
file when present and defaults `N8N_USER_FOLDER` to the ignored
`backend-master/data/n8n` directory, keeping runtime state outside source code.

## Upgrade

Change the exact `n8n` version in `package.json` intentionally, then run:

```sh
make n8n-update
```

Commit the resulting `package.json` and `package-lock.json` together. The update
script never installs `latest` implicitly.

## Phase limitations

The CMS only opens the native n8n editor in a new tab. This phase does not add
Public API integration, workflow synchronization, Core API execution, or an
Automation execution service.

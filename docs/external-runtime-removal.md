# External runtime removal (2026-12-26)

Scope: retire the two external editor integrations (n8n and ComfyUI). Both
workflow list endpoints always returned an empty list and their pages only
launched the external editors. Their UI, routes, API, catalog, seeds and local
runtime installation/launch helpers are removed. This supersedes the earlier
DA-13 workflow-menu preservation decision only for those editor-only pages.

Automation, Multimedia (including Video Download), Core, Agent V2/runit,
ADB/scrcpy Gateway/Producer and shared streaming contracts are unchanged.
The independent LLM scaffold is retained. A canonical Video Download menu
seed exposes the existing route on a fresh installation. An empty Automation
parent is suppressed by the existing navigation builder; the Automation
product and its device permissions remain.

## Upgrade / rollback

No application process or device is uninstalled. Before switching branches,
move any runtime checkout, personal workflows, models, credentials and other
local runtime data to an external protected directory if they are needed.
The legacy ignore paths are deliberately retained to prevent accidental
commits of sensitive local runtime data; the tracked placeholders are removed.
Keep the historical Alembic revisions unchanged.

Migration `20261226_0016` removes the two retired features, permissions, menu
entries and their plan associations only. It does not touch unrelated plans,
products, users, sessions, device registry, or streaming grants.
Custom menus pointing to those removed features/routes are removed as well.
Back up the dedicated database before applying (see
[PostgreSQL guide](../deploy/postgresql/README.md)); the data migration is
intentionally not reversible by Alembic downgrade: restoring a verified
pre-upgrade logical backup into a disposable compatible database and switching
the old code/config back is required to recover deleted menu metadata/grants.

From the repo root, after stopping the project services and checking that the
configured target is the intended dedicated database:

```sh
git fetch origin
git switch refactor/remove-external-runtimes
make db-status
# Use the guide's protected libpq configuration and a fresh archive path.
make db-backup DB_ARCHIVE="$HOME/.phone-server-backups/pre-runtime-removal.dump"
make backend-install
make backend-migrate
cd web && pnpm install --frozen-lockfile && cd ..
make run
```

On a clean database also run the existing first-install admin command
`make backend-create-admin`. Confirm login, Infrastructure Nodes / Screen
Streaming (including USB/LAN control), Multimedia Video Download, and that
no editor menus remain. Do not apply against unrelated PostgreSQL clusters.

## Verification

- Full tracked-source search: no active external-editor integrations; retained
  references are legacy ignore protections, migration history, regression tests
  and documentation explaining this removal.
- Isolated PostgreSQL 16.2 on loopback port 55433, non-superuser app role:
  base revision 0015 migrated and seeded, then candidate upgraded to 0016.
  Verified both retired feature/permission/menu/grant entries gone, unrelated
  `auto.device.view` grant preserved, Video Download menu present. Schema
  verification, catalog sync (zero orphaned features/permissions) and seeding
  succeeded. Full fresh migration plus schema/catalog/seed also succeeded.
- Core: 18 existing tests passed on the disposable upgraded database;
  2 new API/catalog regression tests passed with APP_ENV=test.
- Python compile, catalog validation, generated OpenAPI export and check passed.
- Web: pnpm frozen-lockfile install, Vite route generation and pnpm build
  passed; lint had zero errors and one warning in untouched Infrastructure
  Nodes route. Browser test runner blocked by environment
  `uv_interface_addresses` (no physical browser acceptance).
- Stream Producer build passed; Gateway build passed with
  `npm install --no-package-lock` (existing lockfile rejects npm ci due to
  esbuild optional platform packages). No streaming lockfiles or code changed.
- Physical Android, actual Master services and Video Download execution not
  tested against production/user equipment. PO to verify directly.

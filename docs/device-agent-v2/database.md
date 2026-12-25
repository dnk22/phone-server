# DA-00.5.1 — Postgres.app on the Master Mac

**PARTIAL PASS, 2026-12-13.** The Phone Server cutover passed. Removing the
separate EDB instance remains blocked. DA-00.5 passed on the previous deployment
([original evidence at the merged revision](https://github.com/dnk22/phone-server/blob/0c71eb1/docs/device-agent-v2/database.md)).
No Agent changes are part of this checkpoint.

## Current deployment

Postgres.app 3.0 manages **Phone Server** with PostgreSQL 19.0. Use the app's
Start and Stop controls. Its server entry has start at login enabled. The
backend, Makefile and Agent have no lifecycle hooks. For first install, role
provisioning, PATH, backups and host migration see the [runbook](../../deploy/postgresql/README.md).

| Setting | Value |
|---|---|
| PGDATA | `~/Library/Application Support/Postgres/phone-server-19` |
| Binary directory | `/Applications/Postgres.app/Contents/Versions/19/bin` |
| Cluster name and endpoint | `phone-server`, `127.0.0.1:5433` only |
| Encoding and authentication | UTF8, SCRAM-SHA-256 for TCP, peer on owner-only Unix socket |
| Application | `phone_server` owns `phone_server_dev` and `phone_server_test`, no superuser, create-role or create-db privileges |
| Administration | Separate login role. Protected libpq password file outside the repo. |

```sh
open /Applications/Postgres.app
make db-status
make backend-migrate
make backend-run
# From another terminal
curl -i http://127.0.0.1:8000/ready
```

Use `make backend-create-admin` for a new deployment. Existing accounts and
password hashes were restored. Alembic revision 0006 reads live rows and
requires online migrations.

## Test database

From backend-master/fast-api, use a private `.env.test` copied from the working
local env with both URLs changed to phone_server_test, debug disabled and
registration enabled. The integration test adds a unique regular user per run.
Use an isolated shell with no stale exported settings.

```sh
.venv/bin/python - <<'PY'
import os, subprocess, sys
from dotenv import dotenv_values
from sqlalchemy.engine import make_url
settings = dotenv_values(".env.test")
if not settings.get("DATABASE_URL"):
    raise SystemExit("Missing test URL")
env = {**os.environ, "MIGRATION_DATABASE_URL": "", **settings, "APP_ENV": "test"}
env = {k: v for k, v in env.items() if v is not None}
if make_url(env["DATABASE_URL"]).database != "phone_server_test":
    raise SystemExit("Expected phone_server_test")
subprocess.run(["make", "-C", "../..", "backend-migrate"], env=env, check=True)
subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], env=env, check=True)
PY
```

## Backup and restore

Use [the logical backup procedure](../../deploy/postgresql/README.md#logical-backup-and-disposable-restore)
with `make db-backup` and `make db-restore`. Only fresh disposable destinations
are accepted. Keep the source intact during relocation.

## Validation evidence

Mac, 2026-12-13. Base dev 0c71eb1 after PR #1. Utilities b26db6e.
The signed Desktop DMG was checked with codesign and spctl. The server and
CLI tools use the installed app bundle. macOS reported AppTranslocation for
the GUI process. Actual reboot and login behavior were not tested.

| Check | Observed result |
|---|---|
| Inventory and backup | Two application DBs and a separate empty postgres DB on the old 5433 cluster. Paused Core writers. Saved roles without password verifiers, config, local secrets, plist and zsh backup in a 0700 directory. Both pg_dump custom archives passed pg_restore list, full decode and SHA-256 verification. |
| Restore | Recreated the app role with the preserved password and a new SCRAM verifier. Restored each archive in one transaction into fresh storage. Before resuming Core, counts and ordered row-content hashes matched all 12 public tables in each DB. The two env files matched their backups byte for byte, mode 0600. |
| Database | `make backend-migrate` exited 0 on dev and test at 20260808_0009. Schema, constraints, indexes and Alembic check passed. Sync and seed retained 2 products, 4 features, 6 permissions, 4 menu groups and 11 menus. |
| API | All 3 unittest checks passed. Admin login, signed JWT, refresh rotation, logout, effective permissions, subscription, catalog and navigation HTTP checks passed. OpenAPI matched 59 paths and 101 schemas. |
| Browser | Chrome via Playwright on port 5173 returned 200 on login and navigation. Redirected to /cms/automation/devices, auth/me 200 after reload. |
| Isolation | Stopping Core PID 92585 and restarting as 92587 left PostgreSQL PID 92488 unchanged. Quitting and reopening Postgres.app changed /ready from 200 to 503 and back to 200. Login and data persisted. Final observed server PID 93360. |
| Utilities | db-status ready. db-backup and db-restore passed on the new server. Disposable restore matched head, 1 user, 11 menus and 6 permissions. Disposable copy removed. Attempts to restore to dev or use 5432 failed as intended. |

## Legacy inventory and remaining blocker

- Unloaded the old phone-server-postgresql user LaunchAgent and moved its
  definition outside LaunchAgents. Old dedicated PGDATA is stopped and retained.
  Replaced the EDB PATH entry in .zshrc. Finder moved standalone pgAdmin 4
  9.20 to Trash. Its user profile remains.
- No installed Homebrew PostgreSQL or libpq formula or service was found.
  The inactive Homebrew 18 data directory remains intact. The postgres and
  _postgres system accounts were left intact.
- EDB PostgreSQL 19.0 remains active as system/postgresql-19 PID 85007 at
  wildcard port 5432. Its administrator login required a password and sudo
  was unavailable without authentication. No role inventory, database backup
  or removal was attempted beyond the failed access check. Preserve the
  LaunchDaemon, Stack Builder and EDB installation. Wildcard binding alone
  does not establish Internet reachability.
- Before removing EDB, obtain authorized access, inventory dependencies and
  roles, stop affected writers, back up all databases and configuration and
  verify isolated restores. Only then use the [EDB uninstaller](https://www.enterprisedb.com/docs/supported-open-source/postgresql/uninstalling/)
  at `/Library/PostgreSQL/19/uninstall-postgresql.app`. Preserve old data
  until deletion is separately approved. Do not remove Mac system accounts.

## Rollback on this Mac

The preserved source is `~/Library/Application Support/PhoneServer/data`.
The migration directory is `~/Library/Application Support/PhoneServer/da0051-backup`.
Protect these files. The pre-cutover snapshot excludes later writes.

1. Stop writers, make new logical backups and reconcile post-cutover changes
   before returning to the old snapshot. Check both saved archives with
   `(cd "$HOME/Library/Application Support/PhoneServer/da0051-backup" && shasum -a 256 -c checksums)`.
2. Disable start at login for Phone Server in Postgres.app, stop that server
   and verify port 5433 is free. Keep the Postgres.app data directory intact.
3. If the original EDB 19 binaries and PGDATA are intact, load only the
   archived project definition for emergency rollback. Do not use it to
   manage the new cluster. This command is temporary until logout.

```sh
base="$HOME/Library/Application Support/PhoneServer"
test -x /Library/PostgreSQL/19/bin/postgres &&
test -f "$base/data/phone-server.id" &&
launchctl bootstrap "gui/$(id -u)" "$base/da0051-backup/phone-server-postgresql.plist"
```

4. Verify the old service, run Core with its unchanged env, check readiness,
   counts and login. If the old binaries are unavailable, use logical restore
   into a fresh compatible instance instead. Never run both on one port.

### Deployment persistence

The following records describe the original DA-13–15 migrations. The later external-editor cleanup (20261226_0016) removes only the retired workflow features, their menus, permissions and plan associations; see [upgrade notes](../external-runtime-removal.md).
Versions 20261214_0012 and 0013 move the existing auto.device menu under
Infrastructure, retain media.workflow under Multimedia and let seed_core
create auto.workflow under Automation. Feature codes and role grants stay
intact. Catalog sync registers infra.nodes.deploy without assigning it.

Version 20261214_0014 adds agent_jobs with UUID, actor, device_id, release
manifest digest, binding digest, operation, step, group states, monotonic
version, cancel flag, active flag, timestamps and bounded JSONB events.
uq_agent_jobs_active excludes simultaneous active jobs on a canonical device.
Resume takes a row lock. At most 80 events of up to 900 characters per job
are retained. Completed job metadata and agent_audit are retained for operator
review until archived under the site's retention policy. Unclaimed credentials
are never stored here. Invitations use existing digest-only agent_tickets.
No development reset. Before rollback stop new starts, reconcile active jobs,
archive the database and retain evidence. Downgrading 0014 drops job history.
Prefer reverting the application with additive tables retained.

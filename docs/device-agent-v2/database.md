# DA-00.5 — Dedicated self-hosted PostgreSQL
**PASS on macOS, 2026-12-13.** The dedicated development cluster is running.
[Deployment, configuration, backup, relocation and rollback](../../deploy/postgresql/README.md)
are maintained with the scripts. This checkpoint ends before DA-01.

## Deployment

Reused the private PostgreSQL 19.0 instance from the earlier test on port 5433.
The installed binaries are in `/Library/PostgreSQL/19/bin`. No reinstall,
upgrade, new instance, cloud data import or changes to other clusters.
Data remains under `~/Library/Application Support/PhoneServer/data`. The
private peer socket is in its parent and the rotating logs are in the sibling
`logs` directory. The Mac login user administers the dedicated cluster.

## Approved target
| Item | Value |
|---|---|
| Logical cluster | phone-server |
| OS service label | phone-server-postgresql (or documented platform-qualified equivalent) |
| Binaries | Reuse installed compatible PostgreSQL; no reinstall/upgrade by default |
| Port | 5433 preferred, configurable after conflict check |
| Listen | 127.0.0.1 only |
| Encoding | UTF-8 |
| Authentication | SCRAM-SHA-256, password-protected TCP; restrict local socket access |
| Databases | phone_server_dev, phone_server_test; future phone_server production separately |
| App role | phone_server, LOGIN, NOSUPERUSER, NOCREATEDB, NOCREATEROLE; dedicated administrator separate |
| Storage | Dedicated private PGDATA and logs outside checkout/Git |
| Lifecycle | Independent OS-managed service; no BE/Agent dependency |

No HA, cluster replication, Docker requirement, Supabase stack or remote fallback. Dev/test are separate DBs within this dedicated development instance. PostgreSQL is optional for Agent-only devices. Do not force production/dev into the same instance later.

## Local workflow

The seven explicit db targets call `deploy/postgresql/cluster.py`. The macOS
LaunchAgent starts at user login, independent of the terminal. It does not
restart a manually stopped database. The script validates the dedicated
cluster identifier, launchd job, private paths and endpoint. It refuses the
shared port and unmarked directories. Set both application URLs in private
env files as described in the [Core README](../../backend-master/fast-api/README.md).
Use online Alembic. Revision 0006 reads live data and cannot run as offline SQL.

```sh
make db-init
make db-start
make db-status
make backend-migrate
make backend-create-admin
make backend-run
curl -i http://127.0.0.1:8000/ready
```
Run the admin command during initial setup. Check readiness from another terminal.
Use `make db-stop` and `make db-restart` for explicit maintenance. Core and
`make run` do not manage database lifecycle. Restart Core after editing its environment.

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

macOS, 2026-12-13, PR #1, implementation 2c4439c after branch update ab24ade.
Successful commands exited 0. Rejection tests deliberately returned nonzero.

| Gate | Result |
|---|---|
| Service | `make db-init` twice and `make db-status` kept PID 89683. `make db-restart` returned ready with PID 90041. Clean shutdown recorded by PostgreSQL. |
| Persistence | `plutil -lint` passed for `~/Library/LaunchAgents/phone-server-postgresql.plist`. Loaded in the login domain with RunAtLoad true, KeepAlive false. Login registration verified without logging out or rebooting. |
| Isolation | netstat showed only 127.0.0.1:5433 for the dedicated server. SQL verified UTF8, SCRAM verifier and HBA, peer socket, app role without superuser, create-role or create-db. Both dev and test connected over TCP. Test registration changed the test user count from 2 to 3, dev stayed at 1. |
| Migrations | `make backend-migrate` on both databases verified head 20260808_0009 and required indexes and constraints. `alembic check` reported no operations. Sync preserved 2 products, 4 features and 6 permissions with zero drift. Seed preserved 4 groups and 11 menus. Admin CLI confirmed the existing admin. |
| Regression | `make backend-build`, Core import and `python -m app.scripts.check_openapi --check-file` passed, 59 paths and 101 schemas. All 3 unittest checks passed with the test env. |
| Auth and APIs | Local HTTP smoke verified admin login, JWT signature and subject, refresh rotation, logout, users, products, features, plans, subscriptions, menus, effective permissions and navigation. Regular user checks included HttpOnly cookies and 401/403. |
| Browser | Playwright with headless Chrome at 127.0.0.1:5173/sign-in returned 200 on login and navigation, redirected to /cms/automation/devices and returned 200 on auth/me after reload. |
| Lifecycle | Core on port 18055 stopped as PID 90086 and restarted as 90088 while PostgreSQL retained PID 90041. `make db-stop` produced readiness 503 and health database unavailable. A temporary listener on 5433 survived a rejected db-start. After releasing it, `make db-start` recovered readiness 200 and admin access without restarting Core. PostgreSQL PID 90136. |
| Backup | Custom pg_dump mode 600 restored into phone_server_restore_90158. Head, 1 user, 11 menus and 6 permissions matched dev. Removed disposable DB. Restore to active dev rejected. |
| Shared service | Read-only observations before and after showed system/postgresql-19 PID 85007, the same binary, data path, plist and directory metadata, and unchanged wildcard 5432 listeners. No connection or config changes to this service during dedicated deployment. The wildcard binding is a separate host observation. |
| Scope | No hosted runtime settings in active env files. No Agent changes, other host deployment, physical restart or fresh initdb performed. Linux and Termux remain untested. |

# DA-00.5 — Dedicated self-hosted PostgreSQL
**PARTIAL PASS — dedicated cluster implementation/acceptance pending.** Owner decision: Phone Server uses its own PostgreSQL database cluster (one local instance initialized with initdb, not HA/replication). This supersedes the earlier choice of shared port 5432 and its blocked provisioning instructions. Continue existing PR #1; do not restart or configure the shared instance to finish this checkpoint.

## Audit context
Codex reported native PostgreSQL 19.0 binaries at /Library/PostgreSQL/19/bin, existing system/postgresql-19 LaunchDaemon with data at /Library/PostgreSQL/19/data and port 5432, wildcard listener and authentication unavailable. Leave that service, data, roles, HBA and configuration untouched. Leave old Homebrew data untouched. The temporary isolated 5433 cluster passed backend tests and was stopped/unregistered, data retained outside Git. Audit its actual owner, data path, PG_VERSION, configuration, databases, role, logs and service definition; reuse that cluster if suitable and exclusively Phone Server-owned. Otherwise create a dedicated cluster safely at a new path; preserve the old data. No need to access the shared cluster administrator or change its listener. Wildcard listener is a separate host-security observation, not proof of Internet exposure and not a DA-00.5 gate.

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

## Implementation and portability
- Add deploy/postgresql/ README, minimal configuration templates (postgresql.conf and pg_hba.conf or equivalent managed snippets) and thin scripts for init/start/stop/restart/status/backup/restore. Avoid a custom supervisor; reuse standard PostgreSQL tools and native service manager. Parameterize binary path, PGDATA, port, service label, log path and database names; no hardwired Mac installer paths in portable logic. Mac is the only live deployment required now; document how new Linux/Termux host can use its native supervisor, no claim those profiles are tested. Use safe memory/connection defaults for small hosts, no premature tuning.
- On Mac create/reuse a dedicated launchd definition targeting the dedicated PGDATA and binary with persistent startup (document login vs boot behavior), non-root ownership and bounded logs. A user LaunchAgent may be sufficient for current development; do not require sudo or modify the system LaunchDaemon to manage the project. No simultaneous pg_ctl/launchd supervisors, duplicate processes or restart loop after manual stop. Use safe service stop semantics. Ensure all commands target the dedicated service and verify identity/PGDATA/port before actions. Never call system/postgresql-19 from project targets.
- db-init idempotent: only initialize an empty/new owned directory, validate existing PG_VERSION/config before reuse, refuse conflicts or unsafe paths; never re-init/delete existing data. Use explicit loopback listener, restricted socket directory, SCRAM and minimal HBA. Provision dedicated administrator and app role/databases; preserve existing test data if reused, use fresh schema only when necessary. No Supabase migration or destructive changes. Keep all secrets in private env/state or interactive prompts; no credentials in tracked templates/logs.
- Replace current Makefile wrappers that point to shared 5432 with dedicated-cluster wrappers: db-init, db-start, db-stop, db-restart, db-status, db-backup, db-restore. Restore must explicitly target a fresh disposable DB or require separate deliberate authorization for replacement; never overwrite active schema. Verify status shows actual service, data dir, port and readiness, not just a launchd registration. Do not implicitly start/stop PostgreSQL from make run, backend-run, or Agent installer.
- Update backend-master/fast-api/.env.example, actual private .env/.env.test and README/Makefile to dedicated port 5433 (or chosen explicit port). DATABASE_URL and MIGRATION_DATABASE_URL must target same dedicated database; keep existing validated SQLAlchemy/asyncpg/psycopg/Alembic approach and direct connection settings. Default port configurable, no requirement to hardcode 5433 in BE code. Use local loopback now; future colocated Master works with configuration, no new provider abstraction. Review stale 5432 instructions everywhere. Keep actual .env mode 600 and do not expose secrets.
- Fresh schema/seed as needed using existing online Alembic, schema verification, catalog sync, seed_core, admin CLI. Migration 0006 requires live data; offline SQL failure documented, not a requirement to rewrite migrations for hosting change.

## Current workflow (target commands, not yet implemented)
```sh
make db-init
make db-start
make db-status
make backend-migrate
make backend-create-admin
make backend-run
curl -i http://127.0.0.1:8000/ready
```
Document final commands after implementation. Neither BE startup/shutdown nor make run manages DB lifecycle. /ready reports DB outage and recovers when database returns or documented BE restart needed. Use separate test database. Frontend browser login required for final acceptance.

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

Use matching PostgreSQL tools and interactive password prompts. Keep dumps
outside Git with restricted permissions. Use a fresh destination, never overwrite
the working schema. Run as the dedicated cluster administrator for database creation only. Replace postgres with the configured administrator role if different.

```sh
set -e
umask 077
export PGHOST=127.0.0.1 PGPORT=5433
# Set PATH to the audited matching PostgreSQL tools for this host.
archive=$(mktemp "$HOME/phone-server.XXXXXX")
pg_dump -U phone_server -Fc -f "$archive" phone_server_dev
restore_db="phone_server_restore_$(date +%s)"
createdb -U postgres -O phone_server "$restore_db"
pg_restore -U phone_server --exit-on-error --no-owner -d "$restore_db" "$archive"
psql -U phone_server -d "$restore_db" -c 'SELECT version_num FROM alembic_version' -c 'SELECT count(*) FROM menus'
# After verification only, remove the disposable copy
dropdb -U postgres "$restore_db"
```

To relocate Master, install compatible PostgreSQL binaries on the target, initialize a new dedicated cluster from the same templates, provision roles and restore logical backups into empty databases. Use a compatible pg_dump/pg_restore version, check extensions and ownership, verify counts/schema/API, preserve Master auth/session/Agent secrets, then switch both URLs together. Quiesce writes and retire the old Master at cutover so only one Master is active. Keep source intact for rollback. Do not copy physical PGDATA across OS/architecture or import Supabase system schemas.


## Final acceptance
Re-run DB schema/online Alembic, seed/catalog/admin/auth/RBAC/subscriptions/navigation, test isolation, OpenAPI, browser login and backup/restore on actual persistent dedicated cluster. Validate db-init repeated, service commands, persistent auto-start registration, standalone stop/start/restart, same PostgreSQL PID during BE restart, readiness 200/503/200, retained data, SCRAM and app non-superuser, actual loopback listener, no Supabase runtime. Confirm existing 5432 service PID/config/data/listener unchanged (non-invasive observations only); no administrator access required for that service. Verify port conflict fails safely. Record actual evidence and update roadmap/PR #1; mark PASS only after gates met, otherwise list exact blockers. Do not begin DA-01.

## Validation evidence

- Source baseline dev 3e22385. All nine revisions reviewed. OpenAPI export and
  check matched 59 paths and 101 schemas. Full offline SQL generation fails at
  0006 because it reads live query results. Use online migrations.
- Temporary isolated PostgreSQL 19.0 on 127.0.0.1:5433 only, now stopped and
  unregistered. SCRAM login, non-superuser, only plpgsql, no RLS policies.
  Both fresh databases reached 20260808_0009. Schema and Alembic check passed.
  Sync created 2 products, 4 features and 6 permissions. Seed created 4 menu
  groups and 11 menus. Admin CLI succeeded. Two unittest checks passed including
  HttpOnly, refresh, logout, 401/403, navigation, subscriptions and RBAC.
- On that isolated service, stopping Core PID 87732 and launching 87734 kept
  PostgreSQL PID 87571 and the admin login intact. Readiness went 200 → 503 → 200
  across a DB outage. Direct launchctl bootout caused recovery with open clients.
  A subsequent native pg_ctl stop and start confirmed clean shutdown. A disposable
  restore matched the revision, one user, 11 menus and 6 permissions.
- Historical results above were collected on the temporary 5433 cluster before the dedicated-cluster decision. They are not final acceptance evidence for its persistent deployment. Re-run all gates on the selected dedicated cluster, including browser login, standalone lifecycle, and verification that 5432 remains untouched.

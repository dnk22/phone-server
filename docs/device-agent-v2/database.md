# DA-00.5 — Master PostgreSQL on macOS

**PARTIAL PASS, 2026-12-13.** The selected target is the existing PostgreSQL 19.0
system installation under `/Library/PostgreSQL/19`, installed in the standard
macOS installer layout. Its LaunchDaemon is `system/postgresql-19`
(`RunAtLoad=true`, `KeepAlive=false`, OS user `postgres`, data in
`/Library/PostgreSQL/19/data`). The old Homebrew 18 data directory has no
matching Homebrew server binary. Leave it untouched.

The existing service was running as PID 85007 with wildcard IPv4 and IPv6
listeners on port 5432. Access to its roles, databases and HBA settings requires
administrator credentials. Both local app connection attempts failed authentication.
The Mac owner will restrict the listener and provision access. **The 5432 gate
remains blocked.** Do not start DA-02 or assume the service is private based
on the client URL alone.

## Provision the existing cluster once

Coordinate with all users of the cluster before changing the listener or
restarting. Do not initialize another cluster. As a database administrator,
inspect the current configuration and check for name collisions.

```sh
export PATH="/Library/PostgreSQL/19/bin:$PATH"
psql -X -h 127.0.0.1 -p 5432 -U postgres -d postgres
```

```sql
SHOW data_directory;
SHOW listen_addresses;
SHOW hba_file;
SELECT type, database, user_name, address, auth_method, error FROM pg_hba_file_rules;
SELECT datname, count(*) FROM pg_stat_activity GROUP BY datname;
\du
\l
```

Set `listen_addresses = '127.0.0.1'` in the active PostgreSQL configuration
during an approved maintenance window. Place this rule before any broader
matching HBA rule. Preserve other projects' access rules.

```text
host phone_server_dev,phone_server_test phone_server 127.0.0.1/32 scram-sha-256
```

After the coordinated restart, verify `SHOW listen_addresses` and
`netstat -an -p tcp | grep '\.5432 .*LISTEN'`. Only loopback may be listening.
In psql, run the following for **new names only**. Stop if any name is taken.
Use the same generated password in the interactive prompt and protected local env.

```sql
SET password_encryption = 'scram-sha-256';
CREATE ROLE phone_server LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
\password phone_server
CREATE DATABASE phone_server_dev OWNER phone_server;
CREATE DATABASE phone_server_test OWNER phone_server;
REVOKE ALL ON DATABASE phone_server_dev FROM PUBLIC;
REVOKE ALL ON DATABASE phone_server_test FROM PUBLIC;
```

## Service and application workflow

Run from the repository root. The Make targets use the existing loaded LaunchDaemon.
Start calls `sudo launchctl kickstart system/postgresql-19`. Status calls
`launchctl print system/postgresql-19`. Stop uses PostgreSQL's native
`sudo -u postgres /Library/PostgreSQL/19/bin/pg_ctl -D /Library/PostgreSQL/19/data stop -m smart -w`.
Restart waits for a successful stop before starting. **Stop and restart affect
all projects.** Close clients first. A smart shutdown may keep waiting for
clients after the command times out. Check status before any further action.

```sh
make db-status
make db-start    # only when stopped
make db-stop     # maintenance only
make db-restart  # maintenance only, from running state
```

For a new checkout, copy `backend-master/fast-api/.env.example` to `.env` in
the same directory with mode 600. Fill in the three independent app secrets and
URL-encoded password. Omit MIGRATION_DATABASE_URL to derive the psycopg URL.
Remove stale exported overrides. Direct asyncpg connections use default statement
caching and SQLAlchemy pool pre-ping. No hosted fallback or data import is used.
The empty tracked farm.db dates to the initial scaffold and has no runtime references.

```sh
make backend-migrate       # catalog check, online Alembic, schema, sync, seed
make backend-create-admin # interactive
make backend-run          # or make run for the full stack
curl -i http://127.0.0.1:8000/ready
```

Neither startup nor shutdown manages PostgreSQL or runs migrations. A database
outage returns 503 on /ready and 200 with database unavailable on /health.
Restore the service and recheck readiness. Restart Core after changing its env.
For a safe outage test on a shared host, point a separate Core process at an
unused loopback port with both URLs aligned, then restart it with the correct env.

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
the working schema. Run as the cluster administrator for database creation only.

```sh
set -e
umask 077
export PATH="/Library/PostgreSQL/19/bin:$PATH" PGHOST=127.0.0.1 PGPORT=5432
archive=$(mktemp "$HOME/phone-server.XXXXXX")
pg_dump -U phone_server -Fc -f "$archive" phone_server_dev
restore_db="phone_server_restore_$(date +%s)"
createdb -U postgres -O phone_server "$restore_db"
pg_restore -U phone_server --exit-on-error --no-owner -d "$restore_db" "$archive"
psql -U phone_server -d "$restore_db" -c 'SELECT version_num FROM alembic_version' -c 'SELECT count(*) FROM menus'
# After verification only, remove the disposable copy
dropdb -U postgres "$restore_db"
```

To relocate Master, restore into an empty local database with the same role,
verify schema, counts and API access, then switch both local URLs together.
Keep the source intact for rollback. No Supabase data or managed schemas were imported.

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
- None of those isolated checks certify 5432. Repeat on the selected target
  after provisioning, including browser login and persistence. No changes to
  the shared service, remote database, Agent or later checkpoints.

# Dedicated Phone Server PostgreSQL

On macOS use [Postgres.app](https://postgresapp.com/) for every start, stop
and login setting. Select **Phone Server** in the sidebar. Closing the window
keeps the service available. Quitting the app stops all its servers. No
project LaunchAgent, pg_ctl wrapper, backend or Agent controls its lifecycle.

## Existing Mac

Postgres.app 3.0 provides PostgreSQL 19.0 at
`/Applications/Postgres.app/Contents/Versions/19/bin`. The database directory
is `~/Library/Application Support/Postgres/phone-server-19`. Core connects to
127.0.0.1 port 5433 as phone_server with SCRAM. The macOS login role administers
this cluster. Keep administrator credentials out of Core.

```sh
export PATH="/Applications/Postgres.app/Contents/Versions/19/bin:$PATH"
open /Applications/Postgres.app
make db-status
make backend-migrate
make backend-run
```

The PATH entry is already in the migrated user's .zshrc. Open a new terminal
to pick it up. Always specify the port for manual clients, since the libpq
default may reach an unrelated instance.

## Fresh macOS host

Install the signed app in /Applications and choose a compatible major version.
Use the PATH above, check `postgres --version`, and confirm that port 5433 is
free. Do not initialize the default server on 5432. From the repository root,
initialize only a new private directory. The initial password belongs to the
login administrator. Save it privately.

```sh
(
  set -eu
  umask 077
  data="$HOME/Library/Application Support/Postgres/phone-server-19"
  mkdir -p "$(dirname "$data")"
  mkdir "$data"
  initdb -D "$data" --encoding=UTF8 --locale=C --auth-local=peer --auth-host=scram-sha-256 -W
  cat deploy/postgresql/postgresql.conf.in >> "$data/postgresql.conf"
  cp deploy/postgresql/pg_hba.conf "$data/pg_hba.conf"
)
```

Add the initialized directory in Postgres.app as **Phone Server**, matching
the binary version and port 5433. Enable start at login and start this server.
Use a private libpq password file (0600) with the entry format
`127.0.0.1:5433:*:<login-role>:<admin-password>`. Escape colon and backslash
according to libpq rules. Set PGPASSFILE to the absolute path. On the migrated
Mac the three tools automatically use the following file if present.

```sh
export PGPASSFILE="$HOME/Library/Application Support/PhoneServer/postgresapp.pgpass"
export PGHOST=127.0.0.1 PGPORT=5433 PGDATABASE=postgres
psql -X -c 'SHOW cluster_name' -c 'SHOW data_directory' -c 'SHOW listen_addresses'
```

Verify phone-server, the new directory and loopback before creating anything.
Check existing names with `psql -X -c '\du' -c '\l'`. For new names only:

```sh
createuser -P -S -D -R phone_server
createdb -O phone_server phone_server_dev
createdb -O phone_server phone_server_test
psql -X -v ON_ERROR_STOP=1 -c 'REVOKE ALL ON DATABASE phone_server_dev FROM PUBLIC' -c 'REVOKE ALL ON DATABASE phone_server_test FROM PUBLIC'
```

An empty database named after the Mac login lets Postgres.app list databases
through the owner socket. Create it with `createdb "$(id -un)"` only if missing.
Set private Core env files per [backend setup](../../backend-master/fast-api/README.md).
Use the app role password for both URLs. Check `make db-status`, then migrate
and create the initial admin on a fresh installation.

## Logical backup and disposable restore

The Python 3.10+ utilities require libpq tools and a dedicated local admin.
Use a protected directory outside Git and PGDATA. Backups contain private data.
The helper accepts DB_ADMIN, PG_BIN, PGPORT, DB_DEV, DB_TEST, PGPASSFILE and
DB_NAME (defaults to dev). On non-Mac hosts client programs default to PATH.
The dedicated cluster name, loopback address and database owners are checked
before operations. No command starts a server.

```sh
dir="$HOME/.phone-server-backups"
mkdir -m 700 -p "$dir"
archive="$dir/dev-$(date +%s).dump"
make db-backup DB_ARCHIVE="$archive"
make db-backup DB_NAME=phone_server_test DB_ARCHIVE="$dir/test-$(date +%s).dump"
target="phone_server_restore_$(date +%s)"
make db-restore DB_ARCHIVE="$archive" RESTORE_DB="$target"
# With the explicit PGHOST, PGPORT and PGPASSFILE above
psql -X -d "$target" -c 'SELECT version_num FROM alembic_version' -c 'SELECT count(*) FROM menus'
# Only after checking the disposable name and cluster
dropdb -i "$target"
```

Restore accepts trusted custom archives and a new phone_server_restore_* name.
It uses createdb and a single pg_restore transaction with the app role.
Never retry against an occupied database. A failed restore may leave an empty
disposable DB. Check the exit status before using any archive.

## Moving Master

Quiesce writers, dump both DBs, record roles and grants separately, preserve
settings and secrets privately and verify checksums and archive contents.
Initialize fresh compatible storage and recreate roles on the destination.
For an authorized cutover to empty application databases, use
`pg_restore --single-transaction --no-owner --role=phone_server -d "$db" "$archive"`
for each matching pair. Check row counts, content, sequences and ownership
before Alembic, schema verification, sync and seed. Restart only one Master.
Keep the previous instance offline for rollback. Never copy PGDATA between
platforms. See [the Mac migration record](../../docs/device-agent-v2/database.md)
for the actual rollback procedure.

Linux can use systemd and a future Termux Master can use runit. Choose a
host-native private socket directory, compatible tools and restricted HBA.
Postgres.app is macOS-only. No database is required on Agent-only devices.

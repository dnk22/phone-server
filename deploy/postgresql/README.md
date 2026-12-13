# Dedicated Phone Server PostgreSQL

Run these targets from the repository root as the logged-in Mac user. The
deployment uses Python 3.10+ standard library, compatible PostgreSQL binaries
and a user LaunchAgent. No sudo, Homebrew service, Docker or backend environment
is needed. The shared system instance is outside this deployment.

## Configuration

Export overrides consistently in the shell used for all targets. Choose paths
and a free port before initialization. The script strips inherited libpq
connection settings and uses the cluster owner's private peer socket for
administration. Core connects over TCP with password authentication.

| Variable | Default on the validated Mac |
|---|---|
| PG_BIN | /Library/PostgreSQL/19/bin |
| PGDATA | ~/Library/Application Support/PhoneServer/data |
| PGPORT | 5433, loopback IPv4 only |
| DB_SERVICE | phone-server-postgresql |
| DB_LOG_DIR | ~/Library/Application Support/PhoneServer/logs |
| DB_DEV / DB_TEST | phone_server_dev / phone_server_test |
| DB_NAME | DB_DEV for backup |
| DB_ARCHIVE | New timestamped dump under ~/Library/Application Support/PhoneServer for backup, required absolute path for restore |
| RESTORE_DB | Required new name starting with phone_server_restore_ |

Use short absolute paths outside the checkout, no symlinks, private directories
(mode 700), a service label containing `phone-server` and distinct lowercase
database names. Keep PGDATA separate from logs and backups. Port 5432 is
reserved. Settings must match the installed plist and existing cluster.
Changing an override alone cannot reconfigure an existing installation.

## First use and daily operations

```sh
make db-init
make db-status
make db-stop
make db-start
make db-restart
```

- `db-init` initializes an empty directory using UTF8, local peer authentication
  and SCRAM over TCP. It generates the launchd plist with `plistlib`, starts
  the service and provisions missing databases. On a fresh host, enter a strong
  password twice at the native `createuser -P` prompt. The login user is the
  cluster administrator. The separate `phone_server` login owns both databases
  without superuser, create-role or create-database privileges.
- Repeating init validates the recorded PostgreSQL system identifier, major
  version, paths, port, listener, HBA and service definition. It preserves
  databases, roles and passwords. Unmarked non-empty directories are refused.
  The original DA-00.5 instance was marked once after verifying ownership,
  system ID, configuration and previous use. Never mark unrelated data.
- The generated `~/Library/LaunchAgents/phone-server-postgresql.plist` runs
  postgres directly at user login (`RunAtLoad`). No boot-before-login guarantee.
  PostgreSQL rotates seven weekday log filenames daily. Monitor free space
  during high log volume. `KeepAlive` is disabled. Manual stop uses
  `pg_ctl stop -m fast -w`, rolls back open transactions and leaves the job
  registered but stopped until start or next login. Restart waits for shutdown.
  Start uses `launchctl bootstrap` or `kickstart`. A busy port causes failure.
- Status reports registration, PID, endpoint, PGDATA and readiness. Exit is
  nonzero when unavailable. Check logs before retrying. Never delete a PID file
  or kill another listener to resolve a conflict. If the service is stopped,
  run `make db-start` and recheck `make db-status` and Core `/ready`.
- Configure Core as described in the [backend README](../../backend-master/fast-api/README.md).
  Neither `make run` nor Core controls this service.

## Logical backup and disposable restore

Use a trusted archive only. Restrict access to backups as they contain user
data. The owner runs pg_dump through the private socket. A new archive is
created exclusively. For a custom location, create the private parent first.

```sh
archive="$HOME/Library/Application Support/PhoneServer/dev-$(date +%s).dump"
make db-backup DB_ARCHIVE="$archive"
target="phone_server_restore_$(date +%s)"
make db-restore DB_ARCHIVE="$archive" RESTORE_DB="$target"
```

Restore creates a fresh DB, revokes public access and uses pg_restore as
`phone_server` in a single transaction without importing ACLs or ownership.
Existing destinations fail. Inspect the result before deleting the disposable
copy. With defaults on the audited Mac the socket is in the private parent of
PGDATA. New installations place it inside PGDATA.

```sh
bin="${PG_BIN:-/Library/PostgreSQL/19/bin}"
data="${PGDATA:-$HOME/Library/Application Support/PhoneServer/data}"
sock=$("$bin/postgres" -D "$data" -C unix_socket_directories)
"$bin/psql" -X -h "$sock" -p "${PGPORT:-5433}" -d "$target" -c 'SELECT version_num FROM alembic_version' -c 'SELECT count(*) FROM menus'
# Only after confirming the exact disposable name and cluster
"$bin/dropdb" -i -h "$sock" -p "${PGPORT:-5433}" "$target"
```

## Moving Master and rollback

1. Install compatible server and client binaries. Review versions, encoding,
   extensions and space. Quiesce source writes for the final logical dump.
2. Initialize a dedicated empty data directory with the templates here.
3. Register postgres under the native service manager. On macOS `make db-init`
   covers steps 2–4. On Linux use a dedicated unprivileged systemd service.
   On a future Termux Master use a separate runit service. Set the binary,
   PGDATA, socket, port and rotating logs for that host. Linux and Termux
   are design guidance only. Agent-only devices need no PostgreSQL.
4. Provision the separate owner and application login. Recreate required
   grants and extensions explicitly.
5. Transfer a protected pg_dump archive. Restore with pg_restore into a fresh
   database before seeding. For a move, verify the disposable restore, disconnect
   clients and rename it to a new, unused application database name using ALTER
   DATABASE in psql. Never copy physical PGDATA across OS or architectures.
6. Configure both Core URLs for the new local database and preserve the
   application signing, session and Agent secrets privately.
7. Run `make backend-migrate`. Verify schema, revision, counts and permissions.
8. Start only one Master with `make backend-run`. Check readiness and browser login.
   Keep the source intact. For rollback before new writes, stop the new Core,
   restore the previous private local settings and restart the original Master.
   Reconcile any new writes before reverting later.

To unregister the default development service while preserving data, first
stop Core, then run the following after verifying the label and plist. Store
the disabled definition outside LaunchAgents. Re-run `make db-init` to register
again with the same settings.

```sh
make db-stop
launchctl bootout "gui/$(id -u)/phone-server-postgresql"
mv -n "$HOME/Library/LaunchAgents/phone-server-postgresql.plist" "$HOME/Library/Application Support/PhoneServer/phone-server-postgresql.disabled"
```

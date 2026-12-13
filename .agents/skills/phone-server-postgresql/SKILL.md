---
name: phone-server-postgresql
description: Configure, audit, migrate, test, back up or relocate the dedicated self-hosted PostgreSQL service and Alembic schema for Phone Server Master.
---
# PostgreSQL workflow
Read docs/device-agent-v2/database.md, architecture.md and acceptance.md. Check actual implementation/branch before running any command.
- Reuse installed compatible PostgreSQL binaries. Dedicated phone-server cluster, port 5433 preferred/configurable, own PGDATA/service/logs outside Git, loopback, SCRAM, non-superuser app role; separate dev/test DBs. Audit existing project cluster first; do not touch shared 5432 or other clusters. Never initdb over an existing directory.
- Native service manager owns PostgreSQL; no BE/Agent startup/shutdown coupling. Verify actual PGDATA, PID, port, service identity and readiness before lifecycle changes. Do not run multiple supervisors or restart another service on port conflict. Preserve data and credentials.
- Use deployment scripts under deploy/postgresql/ when implemented; inspect Makefile targets db-init/start/stop/restart/status/backup/restore before invoking. Document exact supported platform commands, no hardcoded OS-specific assumptions in portable logic.
- DATABASE_URL (asyncpg) and MIGRATION_DATABASE_URL (psycopg, optional) target the same intended DB. Check env precedence and redacted URLs, never print secrets. Use native SQLAlchemy pooling; remove only verified obsolete Supabase workarounds. No cloud fallback or remote data changes.
- Use Alembic online migration, existing schema verification, catalog sync, seed and interactive admin CLI. Do not use metadata.create_all or migrate at startup. Migration 0006 uses live data; offline SQL generation limitation is documented. Use fresh local schema + seed unless owner approves data migration.
- Test on isolated test DB; check role, loopback listener, Alembic head, constraints, login/refresh/RBAC and readiness. Verify BE restart keeps DB PID/data; test safe dedicated DB restart, outage/recovery and backup/restore into disposable DB. Confirm shared services unchanged.
- Use logical pg_dump/pg_restore to move across hosts; recreate roles separately, verify compatible versions/extensions, keep source intact and preserve Master secrets. Do not copy physical PGDATA across architectures or overwrite active DB. Record real evidence and blockers.

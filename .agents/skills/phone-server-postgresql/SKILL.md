---
name: phone-server-postgresql
description: Configure, audit, migrate, back up, restore or test the project-dedicated PostgreSQL cluster and Core Alembic schema without touching other databases.
---
# PostgreSQL workflow

- Follow harness and graph database route. Read V2 database decisions and deploy/postgresql/README.md before using commands. Verify exact intended host/port/PGDATA/role and recovery plan; never touch unrelated 5432.
- Preserve dedicated loopback cluster, SCRAM and non-superuser app role. Postgres.app owns macOS lifecycle; native supervisor elsewhere. Do not manage lifecycle from BE, create a second supervisor, initdb over existing data or change remote Supabase.
- Runtime and migration URLs must target the same intended DB; use redacted logs and protected libpq credentials. Use existing Alembic online migration, schema verification, catalog sync and seed/admin flow. No startup migration, metadata.create_all or rewriting applied migrations.
- Test fresh and upgrade paths on disposable databases, schema/head/constraints/catalog/grant preservation, auth/readiness, restart independence and backup/restore as applicable. Pause writers and verify logical backup before authorized real upgrade; restore into new compatible target, not existing live DB. Preserve keys/secrets, source and rollback path.
- Record exact checks, environment and remaining blockers through H-04/H-05. Physical/lifecycle acceptance only when observed.

## Query and schema checklist

- Choose constraints and types to enforce real invariants; define transaction boundaries and concurrency behavior. Add indexes from observed filter/join/order patterns, not for every column; account for index write/storage cost. Use parameter binding and explicit projections, avoid N+1 and unbounded reads. Prefer stable pagination where data size warrants it.
- Bound pool size, acquisition and statement/lock waits for the actual host; estimate total connections across processes before tuning. Don't introduce a separate pooler by default. Avoid remote IO or user interaction inside transactions; choose deterministic lock order and keep transactions short. Handle serialization/deadlock retry only when safe and bounded.
- Inspect plans and representative data before optimizing. Use EXPLAIN ANALYZE only in approved safe contexts (it executes a statement), never on live mutating queries as a diagnostic shortcut. Review migration locks, table rewrite/backfill cost and compatibility; use isolated fresh/upgrade/rollback checks as applicable. Do not import Supabase-specific products or RLS assumptions into this local Core RBAC design.

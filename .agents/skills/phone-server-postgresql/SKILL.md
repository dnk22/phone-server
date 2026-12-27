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

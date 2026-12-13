---
name: phone-server-fastapi
description: Develop or review FastAPI Core and internal Python services, SQLAlchemy/SQLModel/Alembic changes, API contracts, authorization, Agent enrollment and inventory integration.
---
# Backend workflow
- Inspect backend-master/fast-api and the affected backend-master/services module. Read relevant README and V2 contract docs. Follow current module/router/service/repository/schema conventions, async SQLAlchemy and typed Pydantic schemas. Do not introduce generic layers without need.
- Core is the public auth/RBAC boundary; internal services own their domain logic and must not be indiscriminately exposed. Use existing permission definitions and catalog collection, user/session semantics and HttpOnly cookies. Check ownership/authorization on every target; do not trust client or Agent capability claims.
- Keep database ownership single, inventory persistent and live presence ephemeral as V2 specifies. Use migrations, not startup schema creation. Use the PostgreSQL skill for database changes; run only against intended isolated test DB.
- Validate typed API and protocol inputs, timeouts, bounded concurrency, safe errors, credential redaction; no blocking subprocess or network work on event loop. Never send arbitrary shell commands.
- For API changes export/check generated OpenAPI with existing scripts, verify permissions/catalog and update frontend contract consumers. Do not edit openapi.json manually.
- Run focused Python tests with the existing venv, compile/import smoke, relevant migration/schema/catalog checks, and API success/failure/authorization regression. Inspect actual commands in README/Makefile; don't claim skipped checks passed.

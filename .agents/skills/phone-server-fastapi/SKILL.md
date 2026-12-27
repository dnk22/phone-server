---
name: phone-server-fastapi
description: Develop or review Core FastAPI, internal Python services, auth/RBAC, enrollment/inventory, deployment jobs, API schemas and catalog integration.
---
# Backend workflow

- Follow the project harness and graph core, automation or multimedia route. Read the Core/service READMEs and relevant V2 contracts; use the PostgreSQL skill for persistence/migrations.
- Inspect actual router/service/repository/schema dependencies. Maintain Core authorization and durable ownership; Automation live presence and fixed operation execution; optional services own their domain logic. Check ownership/permission/target at server boundary, never trust UI or Agent claims.
- Preserve typed validation, bounded timeouts/concurrency, safe errors, redaction and async nonblocking IO. For provisioning, follow DA-13–15 verified fixed operations, exclusive target, gate version/recheck, cancellation/reconciliation and audit; no arbitrary commands or untrusted artifacts.
- Keep permission definitions, catalog, navigation, http schemas and FE consumers aligned. Export/check generated OpenAPI using existing scripts, not manual edits.
- Run focused success/failure/authorization and service-absence regressions as applicable, compile/import, catalog/contract and isolated migration tests. Record exact results through H-04. Verify real process behavior separately.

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

## Python / API checklist

- Use the repository's Pydantic/SQLModel and injected dependencies for typed request/response boundaries; don't expose ORM/private fields wholesale. Separate validation, authorization and transaction/business logic; retain stable HTTP status/error contracts. Bound pagination and payloads; distinguish missing optional service from authorization denial.
- Reuse application-lifetime clients/pools and close via existing lifespan design; request-scoped sessions must close/rollback on errors and must not be shared across concurrent tasks. Use nonblocking clients in async paths; move bounded blocking work to appropriate existing worker/thread mechanism. Propagate timeout/cancellation and avoid long-lived DB transactions during remote IO.
- Test using existing pytest/HTTPX patterns with dependency overrides isolated and restored; assert durable effects and denial/error paths, not only status codes. Check installed FastAPI version before applying newer APIs; no new dependency syntax or packages as part of unrelated changes. Apply security route when auth, credentials, input or exposure changes.

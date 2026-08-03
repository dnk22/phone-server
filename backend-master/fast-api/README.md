# FastAPI Backend

Core backend foundation for the modular monolith.

## Local Setup

1. Create a virtual environment with Python 3.12+.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and replace placeholder values.
4. Run the API:

   ```bash
   uvicorn app.main:app --reload
   ```

## Database

The runtime application connects to Supabase PostgreSQL through `DATABASE_URL`
using the async SQLAlchemy driver, for example:

```text
postgresql+asyncpg://postgres:password@host:5432/postgres
```

Alembic uses `MIGRATION_DATABASE_URL` when provided. If it is omitted,
`DATABASE_URL` is converted from `postgresql+asyncpg://` to
`postgresql+psycopg://`.

Module models are imported from `app/database/metadata.py` so Alembic can
discover the full SQLModel metadata.

## Migrations

Configure these values in `.env`:

```text
DATABASE_URL=postgresql+asyncpg://...
MIGRATION_DATABASE_URL=postgresql+psycopg://...
```

Useful commands:

```bash
alembic current
alembic history
alembic revision --autogenerate -m "describe migration"
alembic upgrade head
alembic downgrade -1
alembic upgrade head --sql
python -m app.scripts.verify_database_schema
```

Migration rules:

- Do not use `SQLModel.metadata.create_all()` for managed schemas.
- Do not run migrations from FastAPI startup.
- Always review autogenerate output before committing a revision.
- Do not downgrade production databases.
- Commit each revision together with matching model and contract changes.

The migration chain creates the core schema and then removes the obsolete
`role_permissions` table, leaving 14 active core tables. The plan migration adds
a partial unique index ensuring only one default plan per product. Active
subscription uniqueness is enforced in service logic; the migration adds a
lookup index on `user_id`, `product_id`, and `status`.

## Core Seed

Run migrations before seeding:

```bash
alembic upgrade head
```

Seed core system roles and permissions:

```bash
python -m app.scripts.seed_core
```

Validate seed definitions without writing to the database:

```bash
python -m app.scripts.seed_core --dry-run
```

Create or grant the first super admin account:

```bash
python -m app.scripts.create_super_admin --email admin@example.com
```

The admin script asks for the password interactively with hidden input. Do not
pass passwords on the command line. The script ensures the core seed exists,
creates the user when missing, and assigns the `super_admin` role without using
`users.is_admin`. Existing users are not activated or password-reset unless
`--activate-existing` or `--reset-password` is passed.

Seed rules:

- `super_admin` uses `grants_all_permissions=true`.
- The default `user` role is kept only as a system role marker and does not
  grant permissions.
- Roles do not grant product or account permissions; the `role_permissions`
  table has been removed.
- Seed scripts are idempotent and are never run from FastAPI startup.
- Do not commit secrets or database URLs.

## Auth And Sessions

Auth endpoints:

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/forgot-password`
- `POST /api/v1/auth/verify-reset-token`
- `POST /api/v1/auth/reset-password`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `POST /api/v1/auth/logout-all`
- `GET /api/v1/auth/me`
- `GET /api/v1/auth/sessions`
- `DELETE /api/v1/auth/sessions/{session_id}`

Access tokens are short-lived JWTs stored in an HttpOnly cookie. Refresh tokens
are opaque random tokens stored in a separate HttpOnly cookie, and only the
HMAC-SHA256 refresh token hash is stored in `user_sessions`.

Cookie defaults:

```text
ACCESS_TOKEN_COOKIE_NAME=access_token
ACCESS_TOKEN_COOKIE_PATH=/api/v1
REFRESH_TOKEN_COOKIE_NAME=refresh_token
REFRESH_TOKEN_COOKIE_PATH=/api/v1/auth
COOKIE_SAMESITE=lax
```

The Frontend should call the API with credentials enabled, for example Axios
`withCredentials: true`. It should not read, store, or send access tokens in an
`Authorization` header.

Operational notes:

- Run migrations and `python -m app.scripts.seed_core` before public register.
- Frontend requests that use auth cookies must send credentials.
- Refresh rotates the cookie token on every successful call.
- Logout revokes DB sessions; access tokens are checked against DB session state.
- Do not store access or refresh tokens in localStorage.
- Production deployments must use HTTPS with `COOKIE_SECURE=true`.
- Keep `CORS_ORIGINS` as exact origins when `allow_credentials=True`; do not use
  `*`.
- Current CSRF mitigation is `SameSite=Lax`, secure cookies in production, and
  exact CORS origins. Do not use `SameSite=None` in production without adding a
  clear CSRF protection layer.

## Password Reset

Forgot-password requests always return the same public message so callers cannot
discover whether an email address exists. Reset tokens are generated from a
cryptographically secure random source, and only an HMAC-SHA256 token hash is
stored in `password_reset_tokens`.

Password reset behavior:

- `POST /api/v1/auth/forgot-password` invalidates active reset tokens for the
  user, creates a new expiring token, and sends a reset link through the
  configured email sender.
- `POST /api/v1/auth/verify-reset-token` returns only `{ "valid": true }` or
  `{ "valid": false }`; it does not return user or email details.
- `POST /api/v1/auth/reset-password` locks the reset token row, rejects reused
  or expired tokens, hashes the new password with Argon2id, marks the token
  used, invalidates other active reset tokens, revokes all user sessions, and
  clears both auth cookies.

Configure the frontend reset route with `PASSWORD_RESET_FRONTEND_URL`. The
development console email sender records that a reset email was prepared, but
does not log the reset link or raw token.

Production should use `EMAIL_SENDER_BACKEND=smtp` or a future provider-specific
sender with real credentials. Production deployments must add rate limiting for
forgot/reset endpoints, at minimum by request IP and by a hash of the normalized
email, using a gateway, WAF, or shared backing store.

## RBAC Authorization

RBAC endpoints:

- `GET /api/v1/rbac/effective-permissions`

Effective permissions are calculated in one central service. If any active role
assignment points to an active role with `grants_all_permissions=true`, the user
receives every active permission code in the database. This uses the role flag,
not the role code.

Without a grants-all role, effective permissions are:

```text
active plan permissions from active subscriptions
+ active user allow overrides
- active user deny overrides
```

The engine checks timestamps for grants-all role assignments, user permission
overrides, and subscriptions. Active subscription permissions require
`status=active`, `starts_at <= now`, unexpired `expires_at`, an active product,
an active plan, and an active permission. User deny overrides remove
plan/allow permissions, but do not override grants-all roles.

Account-self endpoints such as `/auth/me`, current-user sessions, logout, and
logout-all require authentication plus ownership checks only; they do not use
profile/session permissions.

Use authorization dependencies on protected endpoints:

```python
from fastapi import Depends

from app.modules.rbac.constants import CorePermissionCodes
from app.modules.rbac.dependencies import (
    require_all_permissions,
    require_any_permission,
    require_permission,
)

Depends(require_permission(CorePermissionCodes.USER_READ))
Depends(require_any_permission(CorePermissionCodes.USER_READ, CorePermissionCodes.USER_UPDATE))
Depends(require_all_permissions(CorePermissionCodes.USER_READ, CorePermissionCodes.USER_UPDATE))
```

Menus are not a backend security boundary; API endpoints must check permission
dependencies directly. Permissions are not embedded in JWTs. The current engine
does not use Redis or in-memory caching yet; `get_effective_permissions()` is
the cache boundary for a future `rbac:user:{user_id}` cache.

## Admin User, Role, And Permission APIs

Admin endpoints are under `/api/v1/admin` and require access-cookie
authentication plus RBAC permission dependencies.

User management:

- `GET /admin/users` and `GET /admin/users/{user_id}` require `system.user.read`.
- `POST /admin/users` requires `system.user.create`.
- `PATCH /admin/users/{user_id}` requires `system.user.update`.
- `POST /admin/users/{user_id}/activate` requires `system.user.activate`.
- `POST /admin/users/{user_id}/deactivate` requires `system.user.deactivate`.
- `GET /admin/users/{user_id}/roles` requires `system.user.read`.
- `PUT /admin/users/{user_id}/roles` requires `system.user.assign_role`.
- `GET /admin/users/{user_id}/permission-overrides` requires `system.user.read`.
- `PUT /admin/users/{user_id}/permission-overrides` requires `system.user.assign_permission`.
- `GET /admin/users/{user_id}/effective-permissions` requires `system.user.read`.
- `GET /admin/users/{user_id}/sessions` requires `system.user.view_session`.
- `DELETE /admin/users/{user_id}/sessions/{session_id}` and
  `POST /admin/users/{user_id}/sessions/revoke-all` require
  `system.user.revoke_session`.

Role management:

- `GET /admin/roles` and `GET /admin/roles/{role_id}` require `system.role.read`.
- `POST /admin/roles` requires `system.role.create`.
- `PATCH /admin/roles/{role_id}` requires `system.role.update`.
- `DELETE /admin/roles/{role_id}` requires `system.role.delete`.

Permission management:

- `GET /admin/permissions` and `GET /admin/permissions/{permission_id}` require
  `system.permission.read`.
- `POST /admin/permissions` requires `system.permission.create`.
- `PATCH /admin/permissions/{permission_id}` requires `system.permission.update`.

Admin API rules:

- User creation hashes passwords, assigns the default `user` role, and does not
  create sessions or subscriptions.
- User deactivation revokes active sessions with `account_deactivated`.
- User role and permission override endpoints replace the full assignment set
  and set `assigned_by` to the acting admin.
- System roles cannot be deleted or deactivated; `is_system` and
  `grants_all_permissions` are not writable through the API.
- Roles are not permission carriers. Super admin behavior comes from active
  user role assignments to a grants-all role; product permissions come from
  active subscriptions and plan permissions.
- Operations that would remove the final active grants-all user are rejected.
- Core permission codes are protected from deactivation and contract changes to
  resource/action/product/feature; name and description may still change.
- Permission deactivation takes effect immediately because RBAC only loads
  active permissions.
- Pagination uses `PageResponse` and DB-level limit/offset with whitelisted sort
  fields.

Example call shape:

```bash
curl --cookie "access_token=<cookie-value>" http://localhost:8000/api/v1/admin/users
```

Step 9 does not include Product, Plan, Subscription, Menu CRUD, audit log
tables, or permission caching.

## Product, Plan, And Subscription Management

Admin catalog endpoints:

- `GET/POST /api/v1/admin/products`
- `GET/PATCH /api/v1/admin/products/{product_id}`
- `GET/POST /api/v1/admin/features`
- `GET/PATCH /api/v1/admin/features/{feature_id}`
- `GET/POST /api/v1/admin/plans`
- `GET/PATCH /api/v1/admin/plans/{plan_id}`
- `GET/PUT /api/v1/admin/plans/{plan_id}/permissions`

Admin subscription endpoints:

- `GET/POST /api/v1/admin/subscriptions`
- `GET/PATCH /api/v1/admin/subscriptions/{subscription_id}`
- `POST /api/v1/admin/subscriptions/{subscription_id}/change-plan`
- `POST /api/v1/admin/subscriptions/{subscription_id}/cancel`
- `POST /api/v1/admin/subscriptions/{subscription_id}/suspend`
- `POST /api/v1/admin/subscriptions/{subscription_id}/resume`

Public and current-user endpoints:

- `GET /api/v1/products`
- `GET /api/v1/products/{product_code}`
- `POST /api/v1/products/{product_code}/register`
- `GET /api/v1/subscriptions/my`
- `GET /api/v1/subscriptions/my/{product_code}`
- `POST /api/v1/subscriptions/my/{product_code}/cancel`

Admin endpoints are protected with `system.product.*`, `system.feature.*`,
`system.plan.*`, and `system.subscription.*` permission codes. Public product
listing only exposes active registration-enabled products with an active default
plan. Product registration requires auth and creates a subscription to the
active default plan.

Default plan rules:

- Each product can have only one default plan.
- Creating or patching a default plan unsets the previous default in the same
  transaction.
- A registration-enabled product must keep an active default plan.
- Default plans cannot be deactivated while product registration is enabled.

Plan permission rules:

- A plan can only receive active product-scoped permissions for the same product.
- System permissions with `product_id=null` cannot be assigned to product plans.
- Feature-scoped permissions require an active feature in the same product.

Subscription effectiveness:

```text
status == active
AND starts_at <= now
AND (expires_at IS NULL OR expires_at > now)
AND user/product/plan are active
```

Create, resume, change-plan, and registration operations lock the user/product
subscription set and reject overlapping effective intervals. Changing a plan
keeps history by cancelling the old active record and creating a new record.
Expired active subscriptions are reconciled lazily; when a user has product
history and no effective subscription, the service can create an active default
plan fallback without requiring a cron job. RBAC calls the subscription
entitlement service before loading plan permission codes, so permission changes
take effect immediately.

`auto_renew` is stored as metadata for future billing. Step 10 does not include
payment, invoices, real renewal, cron cleanup, or Menu management.

## Dynamic Navigation Menus

Admin menu endpoints:

- `GET/POST /api/v1/admin/menus`
- `GET /api/v1/admin/menus/tree`
- `GET/PATCH/DELETE /api/v1/admin/menus/{menu_id}`
- `GET/PUT /api/v1/admin/menus/{menu_id}/permissions`

Current-user navigation:

- `GET /api/v1/navigation/menus`

Admin menu endpoints are protected with `system.menu.read`,
`system.menu.create`, `system.menu.update`, `system.menu.delete`, and
`system.menu.assign_permission`. Menus are navigation metadata only; they are
not a backend security boundary. Business APIs must continue to use RBAC
dependencies such as `require_permission(...)`.

Menu rules:

- Menus support two levels: root and child.
- A child must use the same `product_id` as its parent.
- A root with `product_id=null` is global; its children must also be global.
- Updating a menu prevents self-parenting, cycles, and third-level nesting.
- Deleting a menu is allowed only when it has no children.
- `permission_mode=any` shows a menu when the user has at least one assigned
  permission; `permission_mode=all` requires every assigned permission.
- Menus without permissions are visible globally, or for product menus only when
  the user has an effective product entitlement.
- If a child is visible, the parent is automatically included in the returned
  navigation tree.
- A clickless group parent with `path=null` and no visible children is hidden.
- Product-specific menus are hidden when the product is inactive.

Menu permission assignment replaces the full mapping. Global menus can only use
system permissions. Product menus can use system permissions or permissions for
the same product, but not permissions from another product.

Step 11 does not include Redis navigation cache, audit log tables, frontend
integration, or OpenAPI export.

## OpenAPI Contract

`openapi.json` is the API contract source for Frontend integration. Frontend
code generation should read this file, not SQLModel table models, Alembic files,
or database metadata.

Contract commands:

```bash
python -m app.scripts.export_openapi
python -m app.scripts.check_openapi
python -m app.scripts.check_openapi --check-file
```

`export_openapi` imports `app.main`, calls `app.openapi()`, and writes a
deterministic UTF-8 JSON file to `openapi.json`. It prints only the output path,
path count, and schema count. It does not start Uvicorn, run migrations, run
seed scripts, or connect to the database.

`check_openapi` validates the in-memory contract shape, operation ID uniqueness,
common `ErrorResponse` mapping, access-cookie auth scheme, and sensitive
internal field absence. With `--check-file`, it fails if the committed
`openapi.json` has drifted from generated output.

When route or schema code changes, export the contract again. Do not edit
`openapi.json` manually. CI should run the drift check later.

Frontend generation is a later step. The intended workflow is:

1. Export `backend-master/fast-api/openapi.json`.
2. Configure the Frontend generator to read that file.
3. Write generated client code under a generated API folder.
4. Re-export and regenerate after contract changes.
5. Do not edit generated client files by hand.

## Backend Hardening Checklist

Before handing the backend to Frontend or promoting an environment, review
`MANUAL_CHECKLIST.md`.

Final smoke commands that do not require a live database:

```bash
python -m compileall app
python -c "from app.main import app; print(app.title)"
python -m app.scripts.export_openapi
python -m app.scripts.check_openapi
python -m app.scripts.check_openapi --check-file
alembic heads
alembic history
```

Run database-dependent checks only with the intended database environment:

```bash
alembic current
alembic check
python -m app.scripts.verify_database_schema
```

## Health

`GET /health` returns HTTP 200 when the app is alive and reports database
connectivity separately.

`GET /ready` returns HTTP 503 when the database is unavailable.

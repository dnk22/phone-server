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
TEST_MIGRATION_DATABASE_URL=postgresql+psycopg://...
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
- Commit each revision together with matching model/tests changes.

The initial revision creates 15 core tables and a partial unique index ensuring
only one default plan per product. Active subscription uniqueness is enforced in
service logic later; the migration only adds a lookup index on
`user_id`, `product_id`, and `status`.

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

- `super_admin` uses `grants_all_permissions=true`; it does not need
  `role_permissions` rows.
- The default `user` role receives only self-service profile/session
  permissions.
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

Access tokens are JWT Bearer tokens sent with the `Authorization` header.
Refresh tokens are opaque random tokens stored only in an HttpOnly cookie and
only the HMAC-SHA256 hash is stored in `user_sessions`.

Operational notes:

- Run migrations and `python -m app.scripts.seed_core` before public register.
- Frontend requests that use refresh/login/logout cookies must send credentials.
- Refresh rotates the cookie token on every successful call.
- Logout revokes DB sessions; access tokens are checked against DB session state.
- Do not store refresh tokens in localStorage.
- Production cookies should use `COOKIE_SECURE=true`.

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
  clears the refresh cookie.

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
active role permissions
+ active plan permissions from active subscriptions
+ active user allow overrides
- active user deny overrides
```

The engine checks timestamps for role assignments, user permission overrides,
and subscriptions. Active subscription permissions require
`status=active`, `starts_at <= now`, unexpired `expires_at`, an active product,
an active plan, and an active permission. User deny overrides remove
role/plan/allow permissions, but do not override grants-all roles.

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

Admin endpoints are under `/api/v1/admin` and require Bearer authentication plus
RBAC permission dependencies.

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
- `GET /admin/roles/{role_id}/permissions` requires `system.role.read`.
- `PUT /admin/roles/{role_id}/permissions` requires
  `system.role.assign_permission`.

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
- Grants-all roles do not use `role_permissions` mappings.
- Operations that would remove the final active grants-all user are rejected.
- Core permission codes are protected from deactivation and contract changes to
  resource/action/product/feature; name and description may still change.
- Permission deactivation takes effect immediately because RBAC only loads
  active permissions.
- Pagination uses `PageResponse` and DB-level limit/offset with whitelisted sort
  fields.

Example call shape:

```bash
curl -H "Authorization: Bearer <access-token>" http://localhost:8000/api/v1/admin/users
```

Step 9 does not include Product, Plan, Subscription, Menu CRUD, audit log
tables, or permission caching.

## Health

`GET /health` returns HTTP 200 when the app is alive and reports database
connectivity separately.

`GET /ready` returns HTTP 503 when the database is unavailable.

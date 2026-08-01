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

## Health

`GET /health` returns HTTP 200 when the app is alive and reports database
connectivity separately.

`GET /ready` returns HTTP 503 when the database is unavailable.

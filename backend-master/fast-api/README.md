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

## Health

`GET /health` returns HTTP 200 when the app is alive and reports database
connectivity separately.

`GET /ready` returns HTTP 503 when the database is unavailable.

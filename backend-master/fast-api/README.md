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

No tables or migrations are created in Step 1. Future module models should be
imported from `app/database/metadata.py` so Alembic autogenerate can discover
them.

## Health

`GET /health` returns HTTP 200 when the app is alive and reports database
connectivity separately.

`GET /ready` returns HTTP 503 when the database is unavailable.

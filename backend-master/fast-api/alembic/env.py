from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.database.metadata import import_all_models, target_metadata

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

import_all_models()


def _sync_database_url() -> str:
    settings = get_settings()

    if settings.MIGRATION_DATABASE_URL:
        return settings.MIGRATION_DATABASE_URL

    return settings.DATABASE_URL.replace(
        "postgresql+asyncpg://",
        "postgresql+psycopg://",
        1,
    )


def run_migrations_offline() -> None:
    context.configure(
        url=_sync_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=False,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    database_url = _sync_database_url()

    config.set_main_option(
        "sqlalchemy.url",
        database_url.replace("%", "%%"),
    )

    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_schemas=False,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
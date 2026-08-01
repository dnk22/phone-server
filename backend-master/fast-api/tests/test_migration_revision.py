from __future__ import annotations

import ast
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

MIGRATION_PATH = Path(
    "alembic/versions/20260801_0001_create_core_identity_rbac_catalog_subscription_navigation_tables.py"
)

CORE_TABLES = {
    "users",
    "user_sessions",
    "password_reset_tokens",
    "roles",
    "permissions",
    "user_roles",
    "role_permissions",
    "user_permissions",
    "products",
    "features",
    "plans",
    "plan_permissions",
    "user_subscriptions",
    "menus",
    "menu_permissions",
}


def _migration_source() -> str:
    return MIGRATION_PATH.read_text(encoding="utf-8")


def _function_source(name: str) -> str:
    source = _migration_source()
    module = ast.parse(source)
    for node in module.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(source, node) or ""
    raise AssertionError(f"Missing function {name}.")


def test_single_initial_revision_head() -> None:
    config = Config("alembic.ini")
    script = ScriptDirectory.from_config(config)

    assert script.get_heads() == ["20260801_0001"]
    assert len(list(script.walk_revisions())) == 1


def test_upgrade_creates_all_core_tables_without_drops() -> None:
    upgrade_source = _function_source("upgrade")

    for table_name in CORE_TABLES:
        assert f'"{table_name}"' in upgrade_source

    assert "drop_table" not in upgrade_source
    assert "drop_column" not in upgrade_source


def test_downgrade_drops_all_core_tables() -> None:
    downgrade_source = _function_source("downgrade")

    for table_name in CORE_TABLES:
        assert f'drop_table("{table_name}")' in downgrade_source


def test_partial_default_plan_index_exists() -> None:
    source = _migration_source()

    assert "uq_plans_one_default_per_product" in source
    assert 'postgresql_where=sa.text("is_default = true")' in source


def test_subscription_uses_plain_status_lookup_index_not_partial_unique() -> None:
    source = _migration_source()

    assert "ix_user_subscriptions_user_product_status" in source
    assert "uq_user_subscriptions_one_active_per_product" not in source


def test_migration_contains_no_secret_or_unscoped_operations() -> None:
    source = _migration_source().lower()

    assert "postgresql://" not in source
    assert "postgres:password" not in source
    assert "jwt_secret" not in source
    assert "create_all" not in source
    assert "super_admin" not in source

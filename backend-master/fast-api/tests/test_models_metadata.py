from __future__ import annotations

from sqlalchemy import CheckConstraint, DateTime
from sqlalchemy.schema import CreateTable
from sqlalchemy.dialects import postgresql


def test_metadata_contains_all_core_tables() -> None:
    from app.database.metadata import import_all_models, target_metadata

    import_all_models()

    assert set(target_metadata.tables) == {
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


def test_primary_keys_and_composite_mapping_keys() -> None:
    from app.database.metadata import target_metadata

    expected_composite_keys = {
        "user_roles": {"user_id", "role_id"},
        "role_permissions": {"role_id", "permission_id"},
        "user_permissions": {"user_id", "permission_id"},
        "plan_permissions": {"plan_id", "permission_id"},
        "menu_permissions": {"menu_id", "permission_id"},
    }

    for table_name, table in target_metadata.tables.items():
        primary_key_columns = {column.name for column in table.primary_key.columns}
        if table_name in expected_composite_keys:
            assert primary_key_columns == expected_composite_keys[table_name]
        else:
            assert primary_key_columns == {"id"}


def test_sensitive_fields_are_hash_only() -> None:
    from app.database.metadata import target_metadata

    all_columns = {column.name for table in target_metadata.tables.values() for column in table.columns}

    assert "is_admin" not in target_metadata.tables["users"].columns
    assert {"is_system", "grants_all_permissions"}.issubset(set(target_metadata.tables["roles"].columns.keys()))
    assert "refresh_token" not in all_columns
    assert "reset_token" not in all_columns
    assert {"password_hash", "refresh_token_hash", "token_hash"}.issubset(all_columns)


def test_required_check_constraints_exist() -> None:
    from app.database.metadata import target_metadata

    check_names = {
        constraint.name
        for table in target_metadata.tables.values()
        for constraint in table.constraints
        if isinstance(constraint, CheckConstraint)
    }

    assert {
        "ck_user_sessions_status",
        "ck_user_permissions_effect",
        "ck_plans_duration_unit",
        "ck_user_subscriptions_status",
        "ck_menus_permission_mode",
    }.issubset(check_names)


def test_important_foreign_keys_have_expected_ondelete() -> None:
    from app.database.metadata import target_metadata

    foreign_keys = {
        (table.name, column.name): {fk.column.table.name: fk.ondelete for fk in column.foreign_keys}
        for table in target_metadata.tables.values()
        for column in table.columns
        if column.foreign_keys
    }

    assert foreign_keys[("user_sessions", "user_id")] == {"users": "CASCADE"}
    assert foreign_keys[("password_reset_tokens", "user_id")] == {"users": "CASCADE"}
    assert foreign_keys[("user_roles", "assigned_by")] == {"users": "SET NULL"}
    assert foreign_keys[("permissions", "product_id")] == {"products": "SET NULL"}
    assert foreign_keys[("features", "product_id")] == {"products": "CASCADE"}
    assert foreign_keys[("plan_permissions", "permission_id")] == {"permissions": "CASCADE"}
    assert foreign_keys[("user_subscriptions", "plan_id")] == {"plans": "RESTRICT"}
    assert foreign_keys[("menus", "parent_id")] == {"menus": "SET NULL"}
    assert foreign_keys[("menu_permissions", "menu_id")] == {"menus": "CASCADE"}


def test_datetime_columns_are_timezone_aware() -> None:
    from app.database.metadata import target_metadata

    for table in target_metadata.tables.values():
        for column in table.columns:
            if column.name.endswith("_at"):
                assert isinstance(column.type, DateTime)
                assert column.type.timezone is True


def test_import_all_models_and_metadata_import_without_circular_errors() -> None:
    from app.database.metadata import import_all_models, target_metadata

    import_all_models()

    assert len(target_metadata.tables) == 15


def test_postgresql_ddl_compiles_for_all_tables() -> None:
    from app.database.metadata import target_metadata

    dialect = postgresql.dialect()
    for table in target_metadata.sorted_tables:
        assert str(CreateTable(table).compile(dialect=dialect))

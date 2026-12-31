from __future__ import annotations

import sys

from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import Engine

from app.core.config import get_settings

CORE_TABLES = {
    "users",
    "user_sessions",
    "password_reset_tokens",
    "permissions",
    "products",
    "features",
    "plans",
    "plan_permissions",
    "user_subscriptions",
    "menus",
    "menu_groups",
    "agent_nodes",
    "agent_tickets",
    "agent_audit",
    "agent_jobs",
    "agent_network_policies",
    "agent_network_receipts",
    "agent_admission_reservations",
}

REQUIRED_CONSTRAINTS = {
    "users": {"uq_users_email", "uq_users_username"},
    "plans": {"ck_plans_duration_unit", "ck_plans_price_amount_non_negative"},
    "user_sessions": {"ck_user_sessions_status", "uq_user_sessions_refresh_token_hash"},
    "user_subscriptions": {"ck_user_subscriptions_status"},
    "features": {"uq_features_code"},
    "menus": {"uq_menus_code"},
    "menu_groups": {"uq_menu_groups_group_code"},
    "agent_nodes": {"uq_agent_nodes_agent_id", "uq_agent_nodes_credential_digest", "uq_agent_nodes_usb_device_id"},
}

REQUIRED_INDEXES = {
    "users": {"ix_users_is_system_admin"},
    "plans": {"uq_plans_one_default_per_product"},
    "features": {"ix_features_product_code"},
    "permissions": {"ix_permissions_feature_code"},
    "menus": {"ix_menus_product_code", "ix_menus_feature_code", "ix_menus_group_code"},
    "user_subscriptions": {"ix_user_subscriptions_user_product_status"},
    "agent_audit": {"ix_agent_audit_device_id"},
    "agent_admission_reservations": {"ix_agent_admission_reservations_reservation_id"},
}


def _migration_database_url() -> str:
    settings = get_settings()
    url = settings.MIGRATION_DATABASE_URL
    if url:
        return url
    if settings.DATABASE_URL:
        return settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
    raise RuntimeError("MIGRATION_DATABASE_URL is required.")


def _verify(engine: Engine) -> list[str]:
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names(schema="public"))
    errors: list[str] = []

    missing_tables = CORE_TABLES - table_names
    if missing_tables:
        errors.append(f"Missing core tables: {', '.join(sorted(missing_tables))}")

    if "alembic_version" not in table_names:
        errors.append("Missing alembic_version table.")

    for table_name in ("agent_nodes", "agent_tickets"):
        if table_name in table_names:
            columns = {item["name"] for item in inspector.get_columns(table_name, schema="public")}
            if "usb_device_id" not in columns:
                errors.append(f"{table_name} missing usb_device_id")

    for table_name, expected_names in REQUIRED_CONSTRAINTS.items():
        if table_name not in table_names:
            continue
        actual_names = {
            item.get("name")
            for item in (
                inspector.get_check_constraints(table_name, schema="public")
                + inspector.get_unique_constraints(table_name, schema="public")
            )
        }
        missing_names = expected_names - actual_names
        if missing_names:
            errors.append(f"{table_name} missing constraints: {', '.join(sorted(missing_names))}")

    for table_name, expected_names in REQUIRED_INDEXES.items():
        if table_name not in table_names:
            continue
        actual_names = {item.get("name") for item in inspector.get_indexes(table_name, schema="public")}
        missing_names = expected_names - actual_names
        if missing_names:
            errors.append(f"{table_name} missing indexes: {', '.join(sorted(missing_names))}")

    return errors


def main() -> int:
    engine = create_engine(_migration_database_url(), pool_pre_ping=True)
    try:
        errors = _verify(engine)
    finally:
        engine.dispose()

    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1

    print("Database schema verification passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""finalize catalog code relations and remove legacy mappings

Revision ID: 20260808_0008
Revises: 20260808_0007
Create Date: 2026-08-08
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260808_0008"
down_revision: str | None = "20260808_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _count(connection: sa.Connection, query: str) -> int:
    return int(connection.execute(sa.text(query)).scalar_one())


def upgrade() -> None:
    connection = op.get_bind()
    required_columns = (
        ("features", "product_code"),
        ("permissions", "feature_code"),
        ("plans", "product_code"),
        ("user_subscriptions", "product_code"),
        ("plan_permissions", "permission_code"),
    )
    for table, column in required_columns:
        missing = _count(connection, f"SELECT count(*) FROM {table} WHERE {column} IS NULL")
        if missing:
            raise RuntimeError(f"Catalog migration stopped: {table}.{column} has {missing} null value(s).")
    if _count(connection, "SELECT count(*) FROM (SELECT code FROM features GROUP BY code HAVING count(*) > 1) duplicates"):
        raise RuntimeError("Catalog migration stopped: feature codes are not globally unique.")
    mismatched_subscriptions = _count(
        connection,
        """
        SELECT count(*)
        FROM user_subscriptions s
        JOIN plans p ON p.id = s.plan_id
        WHERE s.product_code <> p.product_code
        """,
    )
    if mismatched_subscriptions:
        raise RuntimeError(f"Catalog migration stopped: {mismatched_subscriptions} subscription(s) reference a plan from another product.")

    op.drop_constraint("uq_features_product_id_code", "features", type_="unique")
    op.create_unique_constraint("uq_features_code", "features", ["code"])
    op.alter_column("features", "product_code", existing_type=sa.String(length=100), nullable=False)
    op.create_index("ix_features_product_code", "features", ["product_code"], unique=False)
    op.create_foreign_key("fk_features_product_code_products", "features", "products", ["product_code"], ["code"], ondelete="RESTRICT", onupdate="RESTRICT")

    op.alter_column("permissions", "feature_code", existing_type=sa.String(length=100), nullable=False)
    op.create_index("ix_permissions_feature_code", "permissions", ["feature_code"], unique=False)
    op.create_foreign_key("fk_permissions_feature_code_features", "permissions", "features", ["feature_code"], ["code"], ondelete="RESTRICT", onupdate="RESTRICT")

    op.drop_index("uq_plans_one_default_per_product", table_name="plans")
    op.drop_constraint("uq_plans_product_id_code", "plans", type_="unique")
    op.alter_column("plans", "product_code", existing_type=sa.String(length=100), nullable=False)
    op.create_unique_constraint("uq_plans_product_code_code", "plans", ["product_code", "code"])
    op.create_index("ix_plans_product_code", "plans", ["product_code"], unique=False)
    op.create_index("uq_plans_one_default_per_product", "plans", ["product_code"], unique=True, postgresql_where=sa.text("is_default = true"))
    op.create_foreign_key("fk_plans_product_code_products", "plans", "products", ["product_code"], ["code"], ondelete="RESTRICT", onupdate="RESTRICT")

    op.drop_constraint("pk_plan_permissions", "plan_permissions", type_="primary")
    op.alter_column("plan_permissions", "permission_code", existing_type=sa.String(length=150), nullable=False)
    op.create_primary_key("pk_plan_permissions", "plan_permissions", ["plan_id", "permission_code"])
    op.create_index("ix_plan_permissions_permission_code", "plan_permissions", ["permission_code"], unique=False)
    op.create_foreign_key("fk_plan_permissions_permission_code_permissions", "plan_permissions", "permissions", ["permission_code"], ["code"], ondelete="RESTRICT", onupdate="RESTRICT")

    op.alter_column("user_subscriptions", "product_code", existing_type=sa.String(length=100), nullable=False)
    op.create_index("ix_user_subscriptions_product_code", "user_subscriptions", ["product_code"], unique=False)
    op.create_foreign_key("fk_user_subscriptions_product_code_products", "user_subscriptions", "products", ["product_code"], ["code"], ondelete="RESTRICT", onupdate="RESTRICT")
    op.drop_index("ix_user_subscriptions_user_product_status", table_name="user_subscriptions")
    op.create_index("ix_user_subscriptions_user_product_status", "user_subscriptions", ["user_id", "product_code", "status"], unique=False)

    op.create_index("ix_menus_product_code", "menus", ["product_code"], unique=False)
    op.create_index("ix_menus_feature_code", "menus", ["feature_code"], unique=False)
    op.create_foreign_key("fk_menus_product_code_products", "menus", "products", ["product_code"], ["code"], ondelete="RESTRICT", onupdate="RESTRICT")
    op.create_foreign_key("fk_menus_feature_code_features", "menus", "features", ["feature_code"], ["code"], ondelete="RESTRICT", onupdate="RESTRICT")

    op.drop_table("menu_permissions")
    op.drop_constraint(op.f("ck_menus_permission_mode"), "menus", type_="check")
    op.drop_column("menus", "permission_mode")

    op.drop_constraint("fk_plan_permissions_permission_id_permissions", "plan_permissions", type_="foreignkey")
    op.drop_column("plan_permissions", "permission_id")

    op.drop_constraint("fk_menus_product_id_products", "menus", type_="foreignkey")
    op.drop_index("ix_menus_product_id", table_name="menus")
    op.drop_column("menus", "product_id")

    op.drop_constraint("fk_user_subscriptions_product_id_products", "user_subscriptions", type_="foreignkey")
    op.drop_index("ix_user_subscriptions_product_id", table_name="user_subscriptions")
    op.drop_column("user_subscriptions", "product_id")

    op.drop_constraint("fk_permissions_product_id_products", "permissions", type_="foreignkey")
    op.drop_index("ix_permissions_product_id", table_name="permissions")
    op.drop_column("permissions", "product_id")

    op.drop_constraint("fk_plans_product_id_products", "plans", type_="foreignkey")
    op.drop_index("ix_plans_product_id", table_name="plans")
    op.drop_column("plans", "product_id")

    op.drop_constraint("fk_features_product_id_products", "features", type_="foreignkey")
    op.drop_index("ix_features_product_id", table_name="features")
    op.drop_column("features", "product_id")


def downgrade() -> None:
    raise RuntimeError("This migration intentionally has no automatic downgrade because legacy menu-permission mappings were removed. Restore from backup or use a reviewed data migration.")

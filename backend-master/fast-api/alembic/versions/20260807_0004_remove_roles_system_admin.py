"""remove roles and switch to system admin flag

Revision ID: 20260807_0004
Revises: 20260806_0003
Create Date: 2026-08-07

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "20260807_0004"
down_revision: str | None = "20260806_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


LEGACY_ADMIN_PERMISSION_CODES = (
    "system.user.read",
    "system.user.create",
    "system.user.update",
    "system.user.activate",
    "system.user.deactivate",
    "system.user.assign_role",
    "system.user.assign_permission",
    "system.user.view_session",
    "system.user.revoke_session",
    "system.role.read",
    "system.role.create",
    "system.role.update",
    "system.role.delete",
    "system.permission.read",
    "system.permission.create",
    "system.permission.update",
    "system.product.read",
    "system.product.create",
    "system.product.update",
    "system.feature.read",
    "system.feature.create",
    "system.feature.update",
    "system.plan.read",
    "system.plan.create",
    "system.plan.update",
    "system.plan.assign_permission",
    "system.subscription.read",
    "system.subscription.create",
    "system.subscription.update",
    "system.menu.read",
    "system.menu.create",
    "system.menu.update",
    "system.menu.delete",
    "system.menu.assign_permission",
    "users.read",
    "users.create",
    "users.update",
    "users.activate",
    "users.deactivate",
    "users.roles.assign",
    "users.permissions.assign",
    "users.sessions.read",
    "users.sessions.revoke",
    "roles.read",
    "roles.create",
    "roles.update",
    "roles.delete",
    "permissions.read",
    "permissions.create",
    "permissions.update",
    "products.read",
    "products.create",
    "products.update",
    "features.read",
    "features.create",
    "features.update",
    "plans.read",
    "plans.create",
    "plans.update",
    "plans.permissions.assign",
    "subscriptions.read",
    "subscriptions.create",
    "subscriptions.update",
    "menus.read",
    "menus.create",
    "menus.update",
    "menus.delete",
    "menus.permissions.assign",
)


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("is_system_admin", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.create_index("ix_users_is_system_admin", "users", ["is_system_admin"], unique=False)

    op.execute(
        """
        UPDATE users
        SET is_system_admin = true
        WHERE id IN (
            SELECT ur.user_id
            FROM user_roles ur
            JOIN roles r ON r.id = ur.role_id
            WHERE r.grants_all_permissions = true
              AND r.is_active = true
              AND (ur.starts_at IS NULL OR ur.starts_at <= now())
              AND (ur.expires_at IS NULL OR ur.expires_at > now())
        )
        """
    )

    legacy_codes_sql = ", ".join(f"'{code}'" for code in LEGACY_ADMIN_PERMISSION_CODES)
    op.execute(
        f"""
        DELETE FROM user_subscriptions
        WHERE product_id IN (
            SELECT id FROM products WHERE code = 'core-admin'
        )
        OR plan_id IN (
            SELECT id FROM plans
            WHERE product_id IN (
                SELECT id FROM products WHERE code = 'core-admin'
            )
        )
        """
    )
    op.execute(
        f"""
        DELETE FROM plan_permissions
        WHERE plan_id IN (
            SELECT id FROM plans
            WHERE product_id IN (
                SELECT id FROM products WHERE code = 'core-admin'
            )
        )
        OR permission_id IN (
            SELECT id FROM permissions
            WHERE code IN ({legacy_codes_sql})
               OR product_id IS NULL
               OR product_id IN (
                   SELECT id FROM products WHERE code = 'core-admin'
               )
        )
        """
    )
    op.execute(
        f"""
        DELETE FROM menu_permissions
        WHERE permission_id IN (
            SELECT id FROM permissions
            WHERE code IN ({legacy_codes_sql})
               OR product_id IS NULL
               OR product_id IN (
                   SELECT id FROM products WHERE code = 'core-admin'
               )
        )
        """
    )
    op.execute("DROP TABLE IF EXISTS user_permissions")
    op.execute(
        f"""
        DELETE FROM permissions
        WHERE code IN ({legacy_codes_sql})
           OR product_id IS NULL
           OR product_id IN (
               SELECT id FROM products WHERE code = 'core-admin'
           )
        """
    )
    op.execute(
        """
        DELETE FROM plans
        WHERE product_id IN (
            SELECT id FROM products WHERE code = 'core-admin'
        )
        """
    )
    op.execute("DELETE FROM products WHERE code = 'core-admin'")

    op.execute("ALTER TABLE permissions DROP COLUMN IF EXISTS feature_id")
    op.execute("ALTER TABLE permissions DROP COLUMN IF EXISTS resource")
    op.execute("ALTER TABLE permissions DROP COLUMN IF EXISTS action")
    op.alter_column("permissions", "product_id", nullable=False)

    op.drop_table("user_roles")
    op.drop_table("roles")


def downgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_system", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("grants_all_permissions", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles")),
        sa.UniqueConstraint("code", name="uq_roles_code"),
    )
    op.create_index("ix_roles_is_active", "roles", ["is_active"], unique=False)
    op.create_table(
        "user_roles",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("role_id", sa.UUID(), nullable=False),
        sa.Column("assigned_by", sa.UUID(), nullable=True),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "expires_at IS NULL OR starts_at IS NULL OR expires_at > starts_at",
            name=op.f("ck_user_roles_valid_period"),
        ),
        sa.ForeignKeyConstraint(["assigned_by"], ["users.id"], name=op.f("fk_user_roles_assigned_by_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], name=op.f("fk_user_roles_role_id_roles"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_user_roles_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "role_id", name=op.f("pk_user_roles")),
    )
    op.create_table(
        "user_permissions",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("permission_id", sa.UUID(), nullable=False),
        sa.Column("effect", sa.String(length=10), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("assigned_by", sa.UUID(), nullable=True),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("effect IN ('allow', 'deny')", name=op.f("ck_user_permissions_effect")),
        sa.CheckConstraint(
            "expires_at IS NULL OR starts_at IS NULL OR expires_at > starts_at",
            name=op.f("ck_user_permissions_valid_period"),
        ),
        sa.ForeignKeyConstraint(["assigned_by"], ["users.id"], name=op.f("fk_user_permissions_assigned_by_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["permission_id"], ["permissions.id"], name=op.f("fk_user_permissions_permission_id_permissions"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_user_permissions_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "permission_id", name=op.f("pk_user_permissions")),
    )
    op.alter_column("permissions", "product_id", nullable=True)
    op.drop_index("ix_users_is_system_admin", table_name="users")
    op.drop_column("users", "is_system_admin")

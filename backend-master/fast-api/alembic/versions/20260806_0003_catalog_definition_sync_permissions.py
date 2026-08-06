"""catalog definition sync permissions

Revision ID: 20260806_0003
Revises: 20260803_0002
Create Date: 2026-08-06

"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = "20260806_0003"
down_revision: str | None = "20260803_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    core_product_id = str(uuid.uuid4())
    op.execute(
        sa.text(
            """
            INSERT INTO products (
                id, code, name, description, is_active,
                is_registration_enabled, sort_order, created_at, updated_at
            )
            SELECT
                CAST(:product_id AS uuid),
                'core-admin',
                'Core Admin',
                NULL,
                true,
                true,
                0,
                now(),
                now()
            WHERE NOT EXISTS (
                SELECT 1 FROM products WHERE code = 'core-admin'
            )
            """
        ).bindparams(product_id=core_product_id)
    )
    op.execute(
        """
        UPDATE permissions
        SET product_id = (SELECT id FROM products WHERE code = 'core-admin')
        WHERE product_id IS NULL
        """
    )

    op.drop_index("ix_permissions_feature_id", table_name="permissions")
    op.drop_constraint("fk_permissions_feature_id_features", "permissions", type_="foreignkey")
    op.drop_constraint("fk_permissions_product_id_products", "permissions", type_="foreignkey")
    op.drop_column("permissions", "feature_id")
    op.drop_column("permissions", "resource")
    op.drop_column("permissions", "action")
    op.alter_column("permissions", "product_id", existing_type=postgresql.UUID(as_uuid=True), nullable=False)
    op.create_foreign_key(
        op.f("fk_permissions_product_id_products"),
        "permissions",
        "products",
        ["product_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    # Downgrade restores the old schema only. Dropped resource/action/feature_id
    # values cannot be recovered from this migration.
    op.drop_constraint(op.f("fk_permissions_product_id_products"), "permissions", type_="foreignkey")
    op.alter_column("permissions", "product_id", existing_type=postgresql.UUID(as_uuid=True), nullable=True)
    op.add_column("permissions", sa.Column("feature_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column(
        "permissions",
        sa.Column("resource", sa.String(length=100), nullable=False, server_default="unknown"),
    )
    op.add_column(
        "permissions",
        sa.Column("action", sa.String(length=50), nullable=False, server_default="unknown"),
    )
    op.alter_column("permissions", "resource", server_default=None)
    op.alter_column("permissions", "action", server_default=None)
    op.create_foreign_key(
        op.f("fk_permissions_product_id_products"),
        "permissions",
        "products",
        ["product_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        op.f("fk_permissions_feature_id_features"),
        "permissions",
        "features",
        ["feature_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_permissions_feature_id", "permissions", ["feature_id"], unique=False)

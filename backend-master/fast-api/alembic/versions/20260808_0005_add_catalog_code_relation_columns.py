"""add nullable catalog code relation columns

Revision ID: 20260808_0005
Revises: 20260807_0004
Create Date: 2026-08-08
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260808_0005"
down_revision: str | None = "20260807_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("features", sa.Column("product_code", sa.String(length=100), nullable=True))
    op.add_column("permissions", sa.Column("feature_code", sa.String(length=100), nullable=True))
    op.add_column("plans", sa.Column("product_code", sa.String(length=100), nullable=True))
    op.add_column("user_subscriptions", sa.Column("product_code", sa.String(length=100), nullable=True))
    op.add_column("menus", sa.Column("product_code", sa.String(length=100), nullable=True))
    op.add_column("menus", sa.Column("feature_code", sa.String(length=100), nullable=True))
    op.add_column("plan_permissions", sa.Column("permission_code", sa.String(length=150), nullable=True))

    op.execute("UPDATE features f SET product_code = p.code FROM products p WHERE p.id = f.product_id")
    op.execute("UPDATE plans pl SET product_code = p.code FROM products p WHERE p.id = pl.product_id")
    op.execute("UPDATE user_subscriptions s SET product_code = p.code FROM products p WHERE p.id = s.product_id")
    op.execute("UPDATE menus m SET product_code = p.code FROM products p WHERE p.id = m.product_id")


def downgrade() -> None:
    op.drop_column("plan_permissions", "permission_code")
    op.drop_column("menus", "feature_code")
    op.drop_column("menus", "product_code")
    op.drop_column("user_subscriptions", "product_code")
    op.drop_column("plans", "product_code")
    op.drop_column("permissions", "feature_code")
    op.drop_column("features", "product_code")

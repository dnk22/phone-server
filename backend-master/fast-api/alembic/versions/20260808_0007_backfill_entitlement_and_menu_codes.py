"""backfill entitlement and unambiguous menu feature codes

Revision ID: 20260808_0007
Revises: 20260808_0006
Create Date: 2026-08-08
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260808_0007"
down_revision: str | None = "20260808_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    connection = op.get_bind()
    op.execute("UPDATE plan_permissions pp SET permission_code = p.code FROM permissions p WHERE p.id = pp.permission_id")
    missing = int(connection.execute(sa.text("SELECT count(*) FROM plan_permissions WHERE permission_code IS NULL")).scalar_one())
    if missing:
        raise RuntimeError(f"Catalog migration stopped: {missing} plan permission assignment(s) cannot be mapped to permission codes.")

    ambiguous = list(
        connection.execute(
            sa.text(
                """
                SELECT mp.menu_id
                FROM menu_permissions mp
                JOIN permissions p ON p.id = mp.permission_id
                GROUP BY mp.menu_id
                HAVING count(DISTINCT p.feature_code) > 1 OR bool_or(p.feature_code IS NULL)
                ORDER BY mp.menu_id
                """
            )
        ).scalars()
    )
    if ambiguous:
        raise RuntimeError("Catalog migration stopped: ambiguous legacy menu mappings require manual resolution: " + ", ".join(str(item) for item in ambiguous))

    op.execute(
        """
        UPDATE menus m
        SET feature_code = mapped.feature_code
        FROM (
            SELECT mp.menu_id, min(p.feature_code) AS feature_code
            FROM menu_permissions mp
            JOIN permissions p ON p.id = mp.permission_id
            GROUP BY mp.menu_id
        ) mapped
        WHERE mapped.menu_id = m.id
        """
    )
    mismatched = int(
        connection.execute(
            sa.text(
                """
                SELECT count(*)
                FROM menus m
                JOIN features f ON f.code = m.feature_code
                WHERE m.product_code IS NOT NULL AND m.product_code <> f.product_code
                """
            )
        ).scalar_one()
    )
    if mismatched:
        raise RuntimeError(f"Catalog migration stopped: {mismatched} menu(s) map to a feature from another product.")


def downgrade() -> None:
    op.execute("UPDATE menus SET feature_code = NULL")
    op.execute("UPDATE plan_permissions SET permission_code = NULL")

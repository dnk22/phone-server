"""backfill features from explicit catalog definitions

Revision ID: 20260808_0006
Revises: 20260808_0005
Create Date: 2026-08-08
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260808_0006"
down_revision: str | None = "20260808_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Keep this migration deterministic. At generation time the application has no
# route-level PermissionDefinitions, so both explicit snapshots are empty.
FEATURE_DEFINITIONS: tuple[tuple[str, str, str | None, str], ...] = ()
PERMISSION_FEATURES: tuple[tuple[str, str], ...] = ()


def _scalar(connection: sa.Connection, query: str) -> int:
    return int(connection.execute(sa.text(query)).scalar_one())


def upgrade() -> None:
    connection = op.get_bind()
    for code, name, description, product_code in FEATURE_DEFINITIONS:
        connection.execute(
            sa.text(
                """
                INSERT INTO features (id, product_id, product_code, code, name, description, is_active, created_at, updated_at)
                SELECT CAST(:id AS uuid), p.id, :product_code, :code, :name, :description, true, now(), now()
                FROM products p
                WHERE p.code = :product_code
                ON CONFLICT (product_id, code) DO NOTHING
                """
            ),
            {"id": str(uuid.uuid4()), "product_code": product_code, "code": code, "name": name, "description": description},
        )
        connection.execute(sa.text("UPDATE features SET product_code = :product_code WHERE code = :code"), {"product_code": product_code, "code": code})

    for permission_code, feature_code in PERMISSION_FEATURES:
        connection.execute(sa.text("UPDATE permissions SET feature_code = :feature_code WHERE code = :permission_code"), {"feature_code": feature_code, "permission_code": permission_code})

    unmapped_permissions = _scalar(connection, "SELECT count(*) FROM permissions WHERE feature_code IS NULL")
    if unmapped_permissions:
        raise RuntimeError(f"Catalog migration stopped: {unmapped_permissions} permission(s) have no explicit PermissionDefinition -> FeatureDefinition mapping.")

    definition_codes = {item[0] for item in FEATURE_DEFINITIONS}
    existing_codes = set(connection.execute(sa.text("SELECT code FROM features")).scalars())
    unmanaged = sorted(existing_codes - definition_codes)
    if unmanaged:
        raise RuntimeError("Catalog migration stopped: features are not backed by explicit FeatureDefinitions: " + ", ".join(unmanaged))


def downgrade() -> None:
    op.execute("UPDATE permissions SET feature_code = NULL")

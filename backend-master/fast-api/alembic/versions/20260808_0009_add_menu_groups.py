"""add menu groups

Revision ID: 20260808_0009
Revises: 20260808_0008
Create Date: 2026-08-08
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260808_0009"
down_revision: str | None = "20260808_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "menu_groups",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("group_code", sa.String(length=100), nullable=False),
        sa.Column("group_name", sa.String(length=150), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_menu_groups")),
        sa.UniqueConstraint("group_code", name="uq_menu_groups_group_code"),
    )
    op.add_column("menus", sa.Column("group_code", sa.String(length=100), nullable=True))
    op.create_index("ix_menus_group_code", "menus", ["group_code"], unique=False)
    op.create_foreign_key(
        "fk_menus_group_code_menu_groups",
        "menus",
        "menu_groups",
        ["group_code"],
        ["group_code"],
        ondelete="RESTRICT",
        onupdate="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint("fk_menus_group_code_menu_groups", "menus", type_="foreignkey")
    op.drop_index("ix_menus_group_code", table_name="menus")
    op.drop_column("menus", "group_code")
    op.drop_table("menu_groups")

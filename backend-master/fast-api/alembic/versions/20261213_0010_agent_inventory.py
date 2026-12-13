"""agent_inventory

Revision ID: 20261213_0010
Revises: 20260808_0009
Create Date: 2026-12-13 13:55:14.681632
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261213_0010"
down_revision: str | None = "20260808_0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "agent_audit",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("device_id", sa.String(length=40), nullable=False),
        sa.Column("actor", sa.Uuid(), nullable=True),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column("outcome", sa.String(length=40), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agent_audit")),
    )
    op.create_index(
        op.f("ix_agent_audit_device_id"), "agent_audit", ["device_id"], unique=False
    )
    op.create_table(
        "agent_nodes",
        sa.Column("device_id", sa.String(length=40), nullable=False),
        sa.Column("agent_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("credential_digest", sa.String(length=64), nullable=True),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("device_id", name=op.f("pk_agent_nodes")),
        sa.UniqueConstraint("agent_id", name=op.f("uq_agent_nodes_agent_id")),
        sa.UniqueConstraint(
            "credential_digest", name=op.f("uq_agent_nodes_credential_digest")
        ),
    )
    op.create_table(
        "agent_tickets",
        sa.Column("digest", sa.String(length=64), nullable=False),
        sa.Column("device_id", sa.String(length=40), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("claim", sa.String(length=64), nullable=True),
        sa.PrimaryKeyConstraint("digest", name=op.f("pk_agent_tickets")),
    )


def downgrade() -> None:
    op.drop_table("agent_tickets")
    op.drop_table("agent_nodes")
    op.drop_index(op.f("ix_agent_audit_device_id"), table_name="agent_audit")
    op.drop_table("agent_audit")

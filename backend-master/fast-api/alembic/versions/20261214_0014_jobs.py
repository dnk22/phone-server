"""Persist deployment gates and serialize active targets."""

from alembic import op
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB

revision = "20261214_0014"
down_revision = "20261214_0013"


def upgrade():
    op.create_table(
        "agent_jobs",
        Column("id", Uuid, primary_key=True),
        Column("device_id", String(40), nullable=False),
        Column("actor", Uuid, nullable=False),
        Column("operation", String(16), nullable=False),
        Column("release", String(64), nullable=False),
        Column("binding", String(64), nullable=False),
        Column("state", String(32), nullable=False),
        Column("active", Boolean, nullable=False),
        Column("cancel", Boolean, nullable=False),
        Column("step", Integer, nullable=False),
        Column("version", Integer, nullable=False),
        Column("groups", JSONB, nullable=False),
        Column("logs", JSONB, nullable=False),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "uq_agent_jobs_active",
        "agent_jobs",
        ["device_id"],
        unique=True,
        postgresql_where=text("active"),
    )


def downgrade():
    op.drop_table("agent_jobs")

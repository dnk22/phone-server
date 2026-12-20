"""Persist structured deployment checkpoints (fingerprint, last gate)."""

from alembic import op
from sqlalchemy import Column
from sqlalchemy.dialects.postgresql import JSONB

revision = "20261214_0015"
down_revision = "20261214_0014"


def upgrade():
    op.add_column(
        "agent_jobs",
        Column("context", JSONB, nullable=False, server_default="{}"),
    )


def downgrade():
    op.drop_column("agent_jobs", "context")
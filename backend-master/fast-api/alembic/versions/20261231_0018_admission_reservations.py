"""Durable per-node admission reservations; no network I/O under DB locks."""
from alembic import op
import sqlalchemy as sa

revision = "20261231_0018"
down_revision = "20261230_0017"


def upgrade():
    op.create_table(
        "agent_admission_reservations",
        sa.Column("device_id", sa.String(40), primary_key=True),
        sa.Column("reservation_id", sa.Uuid(), nullable=False, index=True),
        sa.Column("operation", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade():
    op.execute("""DO $$ BEGIN IF EXISTS (SELECT 1 FROM agent_admission_reservations)
      THEN RAISE EXCEPTION 'Reconcile outstanding node admissions before downgrade';
      END IF; END $$""")
    op.drop_table("agent_admission_reservations")

"""Versioned CE-06 per-node network policy and replay receipts."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "20261230_0017"
down_revision = "20261226_0016"


def upgrade():
    op.create_table(
        "agent_network_policies",
        sa.Column("device_id", sa.String(40), sa.ForeignKey("agent_nodes.device_id"), primary_key=True),
        sa.Column("agent_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("lan_access", sa.String(8), nullable=False),
        sa.Column("wan_stream", sa.String(8), nullable=False),
        sa.Column("agent_discovery", sa.String(8), nullable=False),
        sa.Column("fallback_origin_ids", JSONB(), nullable=False),
        sa.Column("origin_catalog_revision", sa.String(64), nullable=False),
        sa.Column("actor", sa.Uuid(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "agent_network_receipts",
        sa.Column("request_id", sa.Uuid(), primary_key=True),
        sa.Column("device_id", sa.String(40), sa.ForeignKey("agent_nodes.device_id"), nullable=False),
        sa.Column("actor", sa.Uuid(), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    # Never silently discard a previously approved deny.
    op.execute("""DO $$ BEGIN IF EXISTS (SELECT 1 FROM agent_network_policies)
      THEN RAISE EXCEPTION 'Reconcile network policies with host allowlists before downgrade';
      END IF; END $$""")
    op.drop_table("agent_network_receipts")
    op.drop_table("agent_network_policies")

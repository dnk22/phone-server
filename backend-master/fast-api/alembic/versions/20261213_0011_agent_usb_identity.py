"""Persist verified USB associations without changing enrolled IDs.

Revision ID: 20261213_0011
Revises: 20261213_0010
"""

import sqlalchemy as sa
from alembic import op

revision = "20261213_0011"
down_revision = "20261213_0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("agent_nodes", sa.Column("usb_device_id", sa.String(40), nullable=True))
    op.create_unique_constraint(
        op.f("uq_agent_nodes_usb_device_id"), "agent_nodes", ["usb_device_id"]
    )
    op.add_column("agent_tickets", sa.Column("usb_device_id", sa.String(40), nullable=True))


def downgrade() -> None:
    op.drop_column("agent_tickets", "usb_device_id")
    op.drop_constraint(op.f("uq_agent_nodes_usb_device_id"), "agent_nodes", type_="unique")
    op.drop_column("agent_nodes", "usb_device_id")

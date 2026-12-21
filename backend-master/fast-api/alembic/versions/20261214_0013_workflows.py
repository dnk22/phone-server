"""Keep media workflows separate from the Automation feature."""

from alembic import op

revision = "20261214_0013"
down_revision = "20261214_0012"


def upgrade():
    op.execute("""
        UPDATE menus SET group_code='multimedia',
          parent_id=(SELECT id FROM menus WHERE code='multimedia')
        WHERE code='media.workflow' AND group_code='automation'
    """)


def downgrade():
    op.execute("""
        UPDATE menus SET group_code='automation',
          parent_id=(SELECT id FROM menus WHERE code='automation')
        WHERE code='media.workflow' AND group_code='multimedia'
    """)

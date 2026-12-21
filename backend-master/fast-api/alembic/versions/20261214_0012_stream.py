"""Relocate streaming without changing feature grants or menu identity."""

import sqlalchemy as sa
from alembic import op

revision = "20261214_0012"
down_revision = "20261213_0011"


def move(group, name, path, position):
    op.get_bind().execute(
        sa.text("""
        UPDATE menus SET group_code=:group, name=:name, path=:path, sort_order=:position,
          parent_id=(SELECT id FROM menus WHERE code=CAST(:group AS varchar))
        WHERE code='auto.device'
    """),
        {"group": group, "name": name, "path": path, "position": position},
    )


def workflow(group):
    op.get_bind().execute(
        sa.text("""
        UPDATE menus SET group_code=:group, parent_id=(SELECT id FROM menus WHERE code=CAST(:group AS varchar))
        WHERE code='media.workflow'
    """),
        {"group": group},
    )


def upgrade():
    workflow("automation")
    move(
        "infrastructure", "Screen Streaming", "/cms/infrastructure/screen-streaming", 30
    )


def downgrade():
    workflow("multimedia")
    move("automation", "Devices", "/cms/automation/devices", 10)

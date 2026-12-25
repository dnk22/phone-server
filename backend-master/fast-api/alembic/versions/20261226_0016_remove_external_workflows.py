"""Remove retired external-editor workflow catalog entries and entitlements."""

from alembic import op

revision = "20261226_0016"
down_revision = "20261214_0015"


def upgrade():
    # Retire only the features owned by the removed editor-launcher pages.
    # Delete dependent entitlements before permissions (RESTRICT foreign keys).
    op.execute("""
        DELETE FROM plan_permissions
        WHERE permission_code IN (
            SELECT code FROM permissions
            WHERE feature_code IN ('auto.workflow', 'media.workflow')
        )
    """)
    op.execute("""
        DELETE FROM menus
        WHERE feature_code IN ('auto.workflow', 'media.workflow')
           OR code IN ('auto.workflow', 'media.workflow')
           OR path IN ('/cms/automation/workflows', '/cms/multimedia/workflows')
    """)
    op.execute("""
        DELETE FROM permissions
        WHERE feature_code IN ('auto.workflow', 'media.workflow')
    """)
    op.execute("""
        DELETE FROM features
        WHERE code IN ('auto.workflow', 'media.workflow')
    """)


def downgrade():
    # The removed plan associations and any custom menu metadata cannot be
    # reconstructed safely. Restore the pre-upgrade logical backup instead.
    raise RuntimeError("Restore the pre-upgrade database backup to roll back workflow removal.")

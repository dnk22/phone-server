from __future__ import annotations

from sqlmodel import SQLModel


def import_all_models() -> None:
    """Import module models here in later steps so Alembic sees metadata."""
    import app.modules.catalog.models  # noqa: F401
    import app.modules.identity.models  # noqa: F401
    import app.modules.navigation.models  # noqa: F401
    import app.modules.rbac.models  # noqa: F401
    import app.modules.subscription.models  # noqa: F401


import_all_models()

target_metadata = SQLModel.metadata

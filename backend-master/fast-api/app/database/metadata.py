from __future__ import annotations

from sqlmodel import SQLModel

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

SQLModel.metadata.naming_convention = NAMING_CONVENTION


def import_all_models() -> None:
    from app.modules.catalog import models as catalog_models
    from app.modules.identity import models as identity_models
    from app.modules.infrastructure import models as infrastructure_models
    from app.modules.navigation import models as navigation_models
    from app.modules.rbac import models as rbac_models
    from app.modules.subscription import models as subscription_models

    _ = (
        infrastructure_models,
        identity_models,
        rbac_models,
        catalog_models,
        subscription_models,
        navigation_models,
    )


import_all_models()

target_metadata = SQLModel.metadata

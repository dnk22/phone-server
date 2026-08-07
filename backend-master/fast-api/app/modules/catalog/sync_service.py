from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.catalog_registry.definitions import FeatureDefinition, PermissionDefinition
from app.core.catalog_registry.types import CatalogDefinitions, CatalogSyncDiff, CatalogSyncResult, FeatureMetadataDrift, MetadataDriftField, PermissionMetadataDrift
from app.core.catalog_registry.validator import validate_catalog_definitions
from app.database.mixins import utc_now
from app.modules.catalog import repository as catalog_repository
from app.modules.catalog.models import Feature, Product
from app.modules.rbac import repository as rbac_repository
from app.modules.rbac.models import Permission


def _drift_value(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


def _fields(comparisons: tuple[tuple[str, object, object], ...]) -> tuple[MetadataDriftField, ...]:
    return tuple(MetadataDriftField(field=field, source_value=_drift_value(source), database_value=_drift_value(database)) for field, source, database in comparisons if source != database)


def _feature_drift(definition: FeatureDefinition, feature: Feature) -> FeatureMetadataDrift | None:
    fields = _fields((("name", definition.name, feature.name), ("description", definition.description, feature.description), ("product_code", definition.product.code, feature.product_code), ("is_active", True, feature.is_active)))
    return FeatureMetadataDrift(feature_code=definition.code, fields=fields) if fields else None


def _permission_drift(definition: PermissionDefinition, permission: Permission) -> PermissionMetadataDrift | None:
    fields = _fields((("name", definition.name, permission.name), ("description", definition.description, permission.description), ("feature_code", definition.feature.code, permission.feature_code), ("is_active", True, permission.is_active)))
    return PermissionMetadataDrift(permission_code=definition.code, fields=fields) if fields else None


async def preview_catalog_sync(session: AsyncSession, definitions: CatalogDefinitions) -> CatalogSyncDiff:
    validate_catalog_definitions(definitions)
    products = {item.code: item for item in await catalog_repository.list_all_products(session)}
    features = {item.code: item for item in await catalog_repository.list_all_features(session)}
    permissions = {item.code: item for item in await rbac_repository.list_all_permissions(session)}

    feature_existing: list[str] = []
    feature_drift: list[FeatureMetadataDrift] = []
    for definition in definitions.features:
        row = features.get(definition.code)
        if row is None:
            continue
        feature_existing.append(definition.code)
        if drift := _feature_drift(definition, row):
            feature_drift.append(drift)

    permission_existing: list[str] = []
    permission_drift: list[PermissionMetadataDrift] = []
    for definition in definitions.permissions:
        row = permissions.get(definition.code)
        if row is None:
            continue
        permission_existing.append(definition.code)
        if drift := _permission_drift(definition, row):
            permission_drift.append(drift)

    return CatalogSyncDiff(
        products_to_create=tuple(sorted(item.code for item in definitions.products if item.code not in products)),
        features_to_create=tuple(sorted(item.code for item in definitions.features if item.code not in features)),
        features_existing=tuple(sorted(feature_existing)),
        feature_metadata_drift=tuple(sorted(feature_drift, key=lambda item: item.feature_code)),
        permissions_to_create=tuple(sorted(item.code for item in definitions.permissions if item.code not in permissions)),
        permissions_existing=tuple(sorted(permission_existing)),
        permission_metadata_drift=tuple(sorted(permission_drift, key=lambda item: item.permission_code)),
        orphaned_features=tuple(sorted(set(features) - {item.code for item in definitions.features})),
        orphaned_permissions=tuple(sorted(set(permissions) - {item.code for item in definitions.permissions})),
    )


async def sync_catalog_definitions(session: AsyncSession, definitions: CatalogDefinitions) -> CatalogSyncResult:
    validate_catalog_definitions(definitions)
    products = {item.code: item for item in await catalog_repository.list_all_products(session)}
    products_created = 0
    for definition in definitions.products:
        if definition.code not in products:
            products[definition.code] = await catalog_repository.create_product(session, Product(code=definition.code, name=definition.name, description=None, is_active=True, is_registration_enabled=True, sort_order=0, created_at=utc_now(), updated_at=utc_now()))
            products_created += 1

    features = {item.code: item for item in await catalog_repository.list_all_features(session)}
    features_created = 0
    feature_drift: list[FeatureMetadataDrift] = []
    for definition in definitions.features:
        feature = features.get(definition.code)
        if feature is None:
            feature = await catalog_repository.create_feature(session, Feature(code=definition.code, product_code=definition.product.code, name=definition.name, description=definition.description, is_active=True, created_at=utc_now(), updated_at=utc_now()))
            features[definition.code] = feature
            features_created += 1
        elif drift := _feature_drift(definition, feature):
            feature_drift.append(drift)

    permissions = {item.code: item for item in await rbac_repository.list_all_permissions(session)}
    permissions_created = 0
    permission_drift: list[PermissionMetadataDrift] = []
    for definition in definitions.permissions:
        permission = permissions.get(definition.code)
        if permission is None:
            permission = await rbac_repository.create_permission(session, code=definition.code, name=definition.name, description=definition.description, is_active=True, feature_code=definition.feature.code)
            permissions[definition.code] = permission
            permissions_created += 1
        elif drift := _permission_drift(definition, permission):
            permission_drift.append(drift)

    return CatalogSyncResult(
        products_created=products_created,
        products_existing=len(definitions.products) - products_created,
        features_created=features_created,
        features_existing=len(definitions.features) - features_created,
        feature_metadata_drift=tuple(sorted(feature_drift, key=lambda item: item.feature_code)),
        permissions_created=permissions_created,
        permissions_existing=len(definitions.permissions) - permissions_created,
        permission_metadata_drift=tuple(sorted(permission_drift, key=lambda item: item.permission_code)),
        orphaned_features=tuple(sorted(set(features) - {item.code for item in definitions.features})),
        orphaned_permissions=tuple(sorted(set(permissions) - {item.code for item in definitions.permissions})),
    )

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.catalog_registry.definitions import PermissionDefinition
from app.core.catalog_registry.types import (
    CatalogDefinitions,
    CatalogSyncDiff,
    CatalogSyncResult,
    PermissionMetadataDrift,
    PermissionMetadataDriftField,
)
from app.core.catalog_registry.validator import validate_catalog_definitions
from app.database.mixins import utc_now
from app.modules.catalog import repository as catalog_repository
from app.modules.catalog.models import Product
from app.modules.rbac import repository as rbac_repository
from app.modules.rbac.models import Permission


def _drift_value(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


def _permission_metadata_drift(
    definition: PermissionDefinition,
    permission: Permission,
    product: Product,
) -> PermissionMetadataDrift | None:
    comparisons = (
        ("name", definition.name, permission.name),
        ("description", definition.description, permission.description),
        ("product", definition.product.code, product.code),
        ("is_active", True, permission.is_active),
    )
    fields = tuple(
        PermissionMetadataDriftField(
            field=field,
            source_value=_drift_value(source_value),
            database_value=_drift_value(database_value),
        )
        for field, source_value, database_value in comparisons
        if source_value != database_value
    )
    if not fields:
        return None
    return PermissionMetadataDrift(permission_code=definition.code, fields=fields)


async def preview_catalog_sync(
    session: AsyncSession,
    definitions: CatalogDefinitions,
) -> CatalogSyncDiff:
    validate_catalog_definitions(definitions)
    product_codes_to_create: list[str] = []
    permission_codes_to_create: list[str] = []
    permission_codes_existing: list[str] = []
    permission_metadata_drift: list[PermissionMetadataDrift] = []

    products_by_code = {
        product.code: product
        for product in [
            await catalog_repository.get_product_by_code(session, definition.code)
            for definition in definitions.products
        ]
        if product is not None
    }
    for definition in definitions.products:
        if definition.code not in products_by_code:
            product_codes_to_create.append(definition.code)

    permission_rows = await rbac_repository.list_all_permissions_with_products(
        session
    )
    db_permissions = {
        permission.code: (permission, product)
        for permission, product in permission_rows
    }

    for definition in definitions.permissions:
        row = db_permissions.get(definition.code)
        if row is None:
            permission_codes_to_create.append(definition.code)
            continue
        permission_codes_existing.append(definition.code)
        drift = _permission_metadata_drift(definition, *row)
        if drift is not None:
            permission_metadata_drift.append(drift)

    definition_permission_codes = {
        definition.code for definition in definitions.permissions
    }
    orphaned = sorted(code for code in db_permissions if code not in definition_permission_codes)
    return CatalogSyncDiff(
        products_to_create=tuple(sorted(product_codes_to_create)),
        permissions_to_create=tuple(sorted(permission_codes_to_create)),
        permissions_existing=tuple(sorted(permission_codes_existing)),
        permission_metadata_drift=tuple(
            sorted(permission_metadata_drift, key=lambda item: item.permission_code)
        ),
        orphaned_permissions=tuple(orphaned),
    )


async def sync_catalog_definitions(
    session: AsyncSession,
    definitions: CatalogDefinitions,
) -> CatalogSyncResult:
    validate_catalog_definitions(definitions)
    products_created = 0
    products_existing = 0
    products_by_code: dict[str, Product] = {}

    for definition in definitions.products:
        product = await catalog_repository.get_product_by_code(session, definition.code)
        if product is None:
            product = await catalog_repository.create_product(
                session,
                Product(
                    code=definition.code,
                    name=definition.name,
                    description=None,
                    is_active=True,
                    is_registration_enabled=True,
                    sort_order=0,
                    created_at=utc_now(),
                    updated_at=utc_now(),
                ),
            )
            products_created += 1
        else:
            products_existing += 1
        products_by_code[definition.code] = product

    permissions_created = 0
    permissions_existing = 0
    permission_metadata_drift: list[PermissionMetadataDrift] = []
    permission_rows = await rbac_repository.list_all_permissions_with_products(
        session
    )
    db_permissions = {
        permission.code: (permission, product)
        for permission, product in permission_rows
    }

    for definition in definitions.permissions:
        product = products_by_code[definition.product.code]
        row = db_permissions.get(definition.code)
        if row is None:
            await rbac_repository.create_permission(
                session,
                code=definition.code,
                name=definition.name,
                description=definition.description,
                is_active=True,
                product_id=product.id,
            )
            permissions_created += 1
            continue
        permissions_existing += 1
        drift = _permission_metadata_drift(definition, *row)
        if drift is not None:
            permission_metadata_drift.append(drift)

    definition_permission_codes = {
        definition.code for definition in definitions.permissions
    }
    orphaned = sorted(code for code in db_permissions if code not in definition_permission_codes)
    return CatalogSyncResult(
        products_created=products_created,
        products_existing=products_existing,
        permissions_created=permissions_created,
        permissions_existing=permissions_existing,
        permission_metadata_drift=tuple(
            sorted(permission_metadata_drift, key=lambda item: item.permission_code)
        ),
        orphaned_permissions=tuple(orphaned),
    )

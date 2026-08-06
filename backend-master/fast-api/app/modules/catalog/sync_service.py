from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.catalog_registry.types import CatalogDefinitions, CatalogSyncDiff, CatalogSyncResult
from app.core.catalog_registry.validator import validate_catalog_definitions
from app.database.mixins import utc_now
from app.modules.catalog import repository as catalog_repository
from app.modules.catalog.models import Product
from app.modules.rbac import repository as rbac_repository
from app.modules.rbac.models import Permission


async def preview_catalog_sync(
    session: AsyncSession,
    definitions: CatalogDefinitions,
) -> CatalogSyncDiff:
    validate_catalog_definitions(definitions)
    product_codes_to_create: list[str] = []
    permission_codes_to_create: list[str] = []
    permission_codes_to_update: list[str] = []
    permission_codes_unchanged: list[str] = []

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

    db_permissions = {permission.code: permission for permission in await rbac_repository.list_all_permissions(session)}
    product_ids_by_code = {code: product.id for code, product in products_by_code.items()}

    for definition in definitions.permissions:
        permission = db_permissions.get(definition.code)
        product_id = product_ids_by_code.get(definition.product.code)
        if permission is None:
            permission_codes_to_create.append(definition.code)
            continue
        if (
            permission.name != definition.name
            or permission.description != definition.description
            or (product_id is not None and permission.product_id != product_id)
        ):
            permission_codes_to_update.append(definition.code)
        else:
            permission_codes_unchanged.append(definition.code)

    definition_permission_codes = {definition.code for definition in definitions.permissions}
    orphaned = sorted(code for code in db_permissions if code not in definition_permission_codes)
    return CatalogSyncDiff(
        products_to_create=tuple(sorted(product_codes_to_create)),
        permissions_to_create=tuple(sorted(permission_codes_to_create)),
        permissions_to_update=tuple(sorted(permission_codes_to_update)),
        permissions_unchanged=tuple(sorted(permission_codes_unchanged)),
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
    permissions_updated = 0
    permissions_unchanged = 0
    db_permissions = {permission.code: permission for permission in await rbac_repository.list_all_permissions(session)}

    for definition in definitions.permissions:
        product = products_by_code[definition.product.code]
        permission = db_permissions.get(definition.code)
        if permission is None:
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
        changes = {
            "name": permission.name != definition.name,
            "description": permission.description != definition.description,
            "product_id": permission.product_id != product.id,
        }
        if any(changes.values()):
            await rbac_repository.update_permission(
                session,
                permission,
                name=definition.name,
                description=definition.description,
                update_description=True,
                product_id=product.id,
                update_product_id=True,
            )
            permissions_updated += 1
        else:
            permissions_unchanged += 1

    definition_permission_codes = {definition.code for definition in definitions.permissions}
    orphaned = sorted(code for code in db_permissions if code not in definition_permission_codes)
    return CatalogSyncResult(
        products_created=products_created,
        products_existing=products_existing,
        permissions_created=permissions_created,
        permissions_updated=permissions_updated,
        permissions_unchanged=permissions_unchanged,
        orphaned_permissions=tuple(orphaned),
    )

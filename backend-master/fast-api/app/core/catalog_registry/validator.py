from __future__ import annotations

import re
from collections.abc import Iterable

from app.core.catalog_registry.definitions import PermissionDefinition, ProductDefinition
from app.core.catalog_registry.exceptions import (
    CatalogDefinitionConflictError,
    CatalogValidationError,
)
from app.core.catalog_registry.types import CatalogDefinitions

PRODUCT_CODE_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
PERMISSION_CODE_RE = re.compile(r"^[a-z][a-z0-9]*(?:\.[a-z0-9]+)+$")


def _validate_product(definition: ProductDefinition) -> None:
    if not isinstance(definition, ProductDefinition):
        raise CatalogValidationError("Product definition must be a ProductDefinition.")
    if not definition.code.strip():
        raise CatalogValidationError("Product definition code is required.")
    if not definition.name.strip():
        raise CatalogValidationError(f"Product {definition.code!r} name is required.")
    if not PRODUCT_CODE_RE.fullmatch(definition.code):
        raise CatalogValidationError(f"Invalid product code format: {definition.code!r}.")


def _validate_permission(definition: PermissionDefinition) -> None:
    if not isinstance(definition, PermissionDefinition):
        raise CatalogValidationError("Permission definition must be a PermissionDefinition.")
    if not definition.code.strip():
        raise CatalogValidationError("Permission definition code is required.")
    if not definition.name.strip():
        raise CatalogValidationError(f"Permission {definition.code!r} name is required.")
    if not definition.description.strip():
        raise CatalogValidationError(f"Permission {definition.code!r} description is required.")
    if not PERMISSION_CODE_RE.fullmatch(definition.code):
        raise CatalogValidationError(f"Invalid permission code format: {definition.code!r}.")
    _validate_product(definition.product)


def normalize_catalog_definitions(
    products: Iterable[ProductDefinition],
    permissions: Iterable[PermissionDefinition],
) -> CatalogDefinitions:
    products_by_code: dict[str, ProductDefinition] = {}
    permissions_by_code: dict[str, PermissionDefinition] = {}

    for product in products:
        _validate_product(product)
        existing = products_by_code.get(product.code)
        if existing is not None and existing != product:
            raise CatalogDefinitionConflictError(f"Conflicting product metadata for {product.code!r}.")
        products_by_code[product.code] = product

    for permission in permissions:
        _validate_permission(permission)
        existing = permissions_by_code.get(permission.code)
        if existing is not None and existing != permission:
            raise CatalogDefinitionConflictError(f"Conflicting permission metadata for {permission.code!r}.")
        permissions_by_code[permission.code] = permission
        existing_product = products_by_code.get(permission.product.code)
        if existing_product is not None and existing_product != permission.product:
            raise CatalogDefinitionConflictError(
                f"Conflicting product metadata for {permission.product.code!r}."
            )
        products_by_code[permission.product.code] = permission.product

    definitions = CatalogDefinitions(
        products=tuple(products_by_code[code] for code in sorted(products_by_code)),
        permissions=tuple(permissions_by_code[code] for code in sorted(permissions_by_code)),
    )
    validate_catalog_definitions(definitions)
    return definitions


def validate_catalog_definitions(definitions: CatalogDefinitions) -> None:
    product_codes = {product.code for product in definitions.products}
    for product in definitions.products:
        _validate_product(product)
    for permission in definitions.permissions:
        _validate_permission(permission)
        if permission.product.code not in product_codes:
            raise CatalogValidationError(
                f"Permission {permission.code!r} references missing product {permission.product.code!r}."
            )

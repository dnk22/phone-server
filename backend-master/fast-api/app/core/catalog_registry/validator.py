from __future__ import annotations

import re
from collections.abc import Iterable

from app.core.catalog_registry.definitions import FeatureDefinition, PermissionDefinition, ProductDefinition
from app.core.catalog_registry.exceptions import CatalogDefinitionConflictError, CatalogValidationError
from app.core.catalog_registry.types import CatalogDefinitions

PRODUCT_CODE_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
DOMAIN_CODE_RE = re.compile(r"^[a-z][a-z0-9]*(?:\.[a-z0-9]+)+$")


def _validate_product(definition: ProductDefinition) -> None:
    if not isinstance(definition, ProductDefinition):
        raise CatalogValidationError("Product definition must be a ProductDefinition.")
    if not definition.code.strip() or not PRODUCT_CODE_RE.fullmatch(definition.code):
        raise CatalogValidationError(f"Invalid product code format: {definition.code!r}.")
    if not definition.name.strip():
        raise CatalogValidationError(f"Product {definition.code!r} name is required.")


def _validate_feature(definition: FeatureDefinition) -> None:
    if not isinstance(definition, FeatureDefinition):
        raise CatalogValidationError("Feature definition must be a FeatureDefinition.")
    if not definition.code.strip() or not DOMAIN_CODE_RE.fullmatch(definition.code):
        raise CatalogValidationError(f"Invalid feature code format: {definition.code!r}.")
    if not definition.name.strip():
        raise CatalogValidationError(f"Feature {definition.code!r} name is required.")
    _validate_product(definition.product)


def _validate_permission(definition: PermissionDefinition) -> None:
    if not isinstance(definition, PermissionDefinition):
        raise CatalogValidationError("Permission definition must be a PermissionDefinition.")
    if not isinstance(definition.feature, FeatureDefinition):
        raise CatalogValidationError(f"Permission {definition.code!r} must reference a FeatureDefinition.")
    if not definition.code.strip() or not DOMAIN_CODE_RE.fullmatch(definition.code):
        raise CatalogValidationError(f"Invalid permission code format: {definition.code!r}.")
    if not definition.name.strip():
        raise CatalogValidationError(f"Permission {definition.code!r} name is required.")
    if not definition.description.strip():
        raise CatalogValidationError(f"Permission {definition.code!r} description is required.")
    _validate_feature(definition.feature)


def normalize_catalog_definitions(
    products: Iterable[ProductDefinition],
    features: Iterable[FeatureDefinition],
    permissions: Iterable[PermissionDefinition],
) -> CatalogDefinitions:
    products_by_code: dict[str, ProductDefinition] = {}
    features_by_code: dict[str, FeatureDefinition] = {}
    permissions_by_code: dict[str, PermissionDefinition] = {}

    def register_product(product: ProductDefinition) -> None:
        _validate_product(product)
        existing = products_by_code.get(product.code)
        if existing is not None and existing != product:
            raise CatalogDefinitionConflictError(f"Conflicting product metadata for {product.code!r}.")
        products_by_code[product.code] = product

    def register_feature(feature: FeatureDefinition) -> None:
        _validate_feature(feature)
        existing = features_by_code.get(feature.code)
        if existing is not None and existing != feature:
            raise CatalogDefinitionConflictError(f"Conflicting feature metadata or product for {feature.code!r}.")
        features_by_code[feature.code] = feature
        register_product(feature.product)

    for product in products:
        register_product(product)
    for feature in features:
        register_feature(feature)
    for permission in permissions:
        _validate_permission(permission)
        existing = permissions_by_code.get(permission.code)
        if existing is not None and existing != permission:
            raise CatalogDefinitionConflictError(f"Conflicting permission metadata or feature for {permission.code!r}.")
        permissions_by_code[permission.code] = permission
        register_feature(permission.feature)

    definitions = CatalogDefinitions(
        products=tuple(products_by_code[code] for code in sorted(products_by_code)),
        features=tuple(features_by_code[code] for code in sorted(features_by_code)),
        permissions=tuple(permissions_by_code[code] for code in sorted(permissions_by_code)),
    )
    validate_catalog_definitions(definitions)
    return definitions


def validate_catalog_definitions(definitions: CatalogDefinitions) -> None:
    product_codes = {product.code for product in definitions.products}
    feature_codes = {feature.code for feature in definitions.features}
    referenced_features = {permission.feature.code for permission in definitions.permissions}

    if len(product_codes) != len(definitions.products):
        raise CatalogValidationError("Duplicate product code found.")
    if len(feature_codes) != len(definitions.features):
        raise CatalogValidationError("Duplicate feature code found.")
    permission_codes = {permission.code for permission in definitions.permissions}
    if len(permission_codes) != len(definitions.permissions):
        raise CatalogValidationError("Duplicate permission code found.")

    for product in definitions.products:
        _validate_product(product)
    for feature in definitions.features:
        _validate_feature(feature)
        if feature.product.code not in product_codes:
            raise CatalogValidationError(f"Feature {feature.code!r} references missing product {feature.product.code!r}.")
        if feature.code not in referenced_features:
            raise CatalogValidationError(f"Feature {feature.code!r} must have at least one permission definition.")
    for permission in definitions.permissions:
        _validate_permission(permission)
        if permission.feature.code not in feature_codes:
            raise CatalogValidationError(f"Permission {permission.code!r} references missing feature {permission.feature.code!r}.")

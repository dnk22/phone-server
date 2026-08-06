from __future__ import annotations

from dataclasses import dataclass

from app.core.catalog_registry.definitions import PermissionDefinition, ProductDefinition


@dataclass(frozen=True, slots=True)
class CatalogDefinitions:
    products: tuple[ProductDefinition, ...]
    permissions: tuple[PermissionDefinition, ...]


@dataclass(frozen=True, slots=True)
class CatalogSyncDiff:
    products_to_create: tuple[str, ...]
    permissions_to_create: tuple[str, ...]
    permissions_to_update: tuple[str, ...]
    permissions_unchanged: tuple[str, ...]
    orphaned_permissions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CatalogSyncResult:
    products_created: int
    products_existing: int
    permissions_created: int
    permissions_updated: int
    permissions_unchanged: int
    orphaned_permissions: tuple[str, ...]

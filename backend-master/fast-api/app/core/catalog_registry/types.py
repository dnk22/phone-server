from __future__ import annotations

from dataclasses import dataclass

from app.core.catalog_registry.definitions import PermissionDefinition, ProductDefinition


@dataclass(frozen=True, slots=True)
class CatalogDefinitions:
    products: tuple[ProductDefinition, ...]
    permissions: tuple[PermissionDefinition, ...]


@dataclass(frozen=True, slots=True)
class PermissionMetadataDriftField:
    field: str
    source_value: str | None
    database_value: str | None


@dataclass(frozen=True, slots=True)
class PermissionMetadataDrift:
    permission_code: str
    fields: tuple[PermissionMetadataDriftField, ...]


@dataclass(frozen=True, slots=True)
class CatalogSyncDiff:
    products_to_create: tuple[str, ...]
    permissions_to_create: tuple[str, ...]
    permissions_existing: tuple[str, ...]
    permission_metadata_drift: tuple[PermissionMetadataDrift, ...]
    orphaned_permissions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CatalogSyncResult:
    products_created: int
    products_existing: int
    permissions_created: int
    permissions_existing: int
    permission_metadata_drift: tuple[PermissionMetadataDrift, ...]
    orphaned_permissions: tuple[str, ...]

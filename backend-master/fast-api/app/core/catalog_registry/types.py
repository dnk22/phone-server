from __future__ import annotations

from dataclasses import dataclass

from app.core.catalog_registry.definitions import FeatureDefinition, PermissionDefinition, ProductDefinition


@dataclass(frozen=True, slots=True)
class CatalogDefinitions:
    products: tuple[ProductDefinition, ...]
    features: tuple[FeatureDefinition, ...]
    permissions: tuple[PermissionDefinition, ...]


@dataclass(frozen=True, slots=True)
class MetadataDriftField:
    field: str
    source_value: str | None
    database_value: str | None


@dataclass(frozen=True, slots=True)
class FeatureMetadataDrift:
    feature_code: str
    fields: tuple[MetadataDriftField, ...]


@dataclass(frozen=True, slots=True)
class PermissionMetadataDrift:
    permission_code: str
    fields: tuple[MetadataDriftField, ...]


@dataclass(frozen=True, slots=True)
class CatalogSyncDiff:
    products_to_create: tuple[str, ...]
    features_to_create: tuple[str, ...]
    features_existing: tuple[str, ...]
    feature_metadata_drift: tuple[FeatureMetadataDrift, ...]
    permissions_to_create: tuple[str, ...]
    permissions_existing: tuple[str, ...]
    permission_metadata_drift: tuple[PermissionMetadataDrift, ...]
    orphaned_features: tuple[str, ...]
    orphaned_permissions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CatalogSyncResult:
    products_created: int
    products_existing: int
    features_created: int
    features_existing: int
    feature_metadata_drift: tuple[FeatureMetadataDrift, ...]
    permissions_created: int
    permissions_existing: int
    permission_metadata_drift: tuple[PermissionMetadataDrift, ...]
    orphaned_features: tuple[str, ...]
    orphaned_permissions: tuple[str, ...]


# Compatibility alias for callers that used the old permission-specific field type.
PermissionMetadataDriftField = MetadataDriftField

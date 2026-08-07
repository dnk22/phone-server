from __future__ import annotations

import argparse
import asyncio
import logging

from app.core.catalog_registry.collector import collect_catalog_definitions
from app.core.catalog_registry.types import FeatureMetadataDrift, PermissionMetadataDrift
from app.core.catalog_registry.validator import validate_catalog_definitions
from app.database.metadata import import_all_models
from app.modules.catalog.sync_service import preview_catalog_sync, sync_catalog_definitions
from app.scripts.common import cli_session

import_all_models()

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sync catalog products, features, and permissions from route definitions.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Collect and validate definitions without opening DB.")
    mode.add_argument("--dry-run", action="store_true", help="Calculate DB diff and roll back.")
    return parser


def _print_definition_summary(products: int, features: int, permissions: int) -> None:
    print("Catalog definitions:")
    print(f"- Products: {products}")
    print(f"- Features: {features}")
    print(f"- Permissions: {permissions}")


def _print_result(
    *,
    products_created: int,
    products_existing: int,
    features_created: int,
    features_existing: int,
    feature_metadata_drift: tuple[FeatureMetadataDrift, ...],
    permissions_created: int,
    permissions_existing: int,
    permission_metadata_drift: tuple[PermissionMetadataDrift, ...],
    orphaned_features: tuple[str, ...],
    orphaned_permissions: tuple[str, ...],
) -> None:
    print("")
    print("Sync result:")
    print(f"- Products created: {products_created}")
    print(f"- Products existing: {products_existing}")
    print(f"- Features created: {features_created}")
    print(f"- Features existing: {features_existing}")
    print(f"- Feature metadata drift: {len(feature_metadata_drift)}")
    for drift in feature_metadata_drift:
        print(f"  - {drift.feature_code}")
        for field in drift.fields:
            print(f"    - {field.field}: source={field.source_value!r}, db={field.database_value!r}")
    print(f"- Permissions created: {permissions_created}")
    print(f"- Permissions existing: {permissions_existing}")
    print(f"- Permission metadata drift: {len(permission_metadata_drift)}")
    if permission_metadata_drift:
        print("- Permission metadata drift details:")
        for drift in permission_metadata_drift:
            print(f"  - {drift.permission_code}")
            for field in drift.fields:
                print(
                    f"    - {field.field}: "
                    f"source={field.source_value!r}, db={field.database_value!r}"
                )
    print(f"- Orphaned features: {len(orphaned_features)}")
    for code in orphaned_features:
        print(f"  - {code}")
    print(f"- Orphaned permissions: {len(orphaned_permissions)}")
    if orphaned_permissions:
        print("- Orphaned permission codes:")
        for code in orphaned_permissions:
            print(f"  - {code}")


async def run(*, check: bool = False, dry_run: bool = False) -> int:
    from app.main import app

    definitions = collect_catalog_definitions(app)
    validate_catalog_definitions(definitions)
    _print_definition_summary(len(definitions.products), len(definitions.features), len(definitions.permissions))

    if check:
        return 0

    async with cli_session() as session:
        async with session.begin():
            if dry_run:
                diff = await preview_catalog_sync(session, definitions)
                _print_result(
                    products_created=len(diff.products_to_create),
                    products_existing=len(definitions.products) - len(diff.products_to_create),
                    features_created=len(diff.features_to_create),
                    features_existing=len(diff.features_existing),
                    feature_metadata_drift=diff.feature_metadata_drift,
                    permissions_created=len(diff.permissions_to_create),
                    permissions_existing=len(diff.permissions_existing),
                    permission_metadata_drift=diff.permission_metadata_drift,
                    orphaned_features=diff.orphaned_features,
                    orphaned_permissions=diff.orphaned_permissions,
                )
                await session.rollback()
                return 0

            result = await sync_catalog_definitions(session, definitions)
            _print_result(
                products_created=result.products_created,
                products_existing=result.products_existing,
                features_created=result.features_created,
                features_existing=result.features_existing,
                feature_metadata_drift=result.feature_metadata_drift,
                permissions_created=result.permissions_created,
                permissions_existing=result.permissions_existing,
                permission_metadata_drift=result.permission_metadata_drift,
                orphaned_features=result.orphaned_features,
                orphaned_permissions=result.orphaned_permissions,
            )
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return asyncio.run(run(check=args.check, dry_run=args.dry_run))
    except Exception as exc:
        logger.error("Catalog sync failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

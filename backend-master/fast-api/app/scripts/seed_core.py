from __future__ import annotations

import argparse
import asyncio
import logging
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rbac.constants import (
    DEFAULT_USER_PERMISSION_CODES,
    DEFAULT_USER_ROLE_CODE,
    SUPER_ADMIN_ROLE_CODE,
)
from app.database.metadata import import_all_models

import_all_models()
from app.modules.rbac.models import Permission, Role, RolePermission
from app.scripts.common import cli_session

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RoleSeed:
    code: str
    name: str
    description: str
    is_system: bool
    grants_all_permissions: bool
    is_active: bool


@dataclass(frozen=True)
class PermissionSeed:
    code: str
    name: str
    resource: str
    action: str
    description: str | None = None
    is_active: bool = True


SYSTEM_ROLES = (
    RoleSeed(
        code=SUPER_ADMIN_ROLE_CODE,
        name="Super Admin",
        description="Toan quyen quan tri he thong",
        is_system=True,
        grants_all_permissions=True,
        is_active=True,
    ),
    RoleSeed(
        code=DEFAULT_USER_ROLE_CODE,
        name="User",
        description="Vai tro nguoi dung mac dinh",
        is_system=True,
        grants_all_permissions=False,
        is_active=True,
    ),
)

SYSTEM_PERMISSIONS = (
    PermissionSeed("system.user.read", "Read users", "user", "read"),
    PermissionSeed("system.user.create", "Create users", "user", "create"),
    PermissionSeed("system.user.update", "Update users", "user", "update"),
    PermissionSeed("system.user.activate", "Activate users", "user", "activate"),
    PermissionSeed("system.user.deactivate", "Deactivate users", "user", "deactivate"),
    PermissionSeed("system.user.assign_role", "Assign user roles", "user", "assign_role"),
    PermissionSeed("system.user.assign_permission", "Assign user permissions", "user", "assign_permission"),
    PermissionSeed("system.user.view_session", "View user sessions", "user", "view_session"),
    PermissionSeed("system.user.revoke_session", "Revoke user sessions", "user", "revoke_session"),
    PermissionSeed("system.role.read", "Read roles", "role", "read"),
    PermissionSeed("system.role.create", "Create roles", "role", "create"),
    PermissionSeed("system.role.update", "Update roles", "role", "update"),
    PermissionSeed("system.role.delete", "Delete roles", "role", "delete"),
    PermissionSeed("system.role.assign_permission", "Assign role permissions", "role", "assign_permission"),
    PermissionSeed("system.permission.read", "Read permissions", "permission", "read"),
    PermissionSeed("system.permission.create", "Create permissions", "permission", "create"),
    PermissionSeed("system.permission.update", "Update permissions", "permission", "update"),
    PermissionSeed("system.product.read", "Read products", "product", "read"),
    PermissionSeed("system.product.create", "Create products", "product", "create"),
    PermissionSeed("system.product.update", "Update products", "product", "update"),
    PermissionSeed("system.feature.read", "Read features", "feature", "read"),
    PermissionSeed("system.feature.create", "Create features", "feature", "create"),
    PermissionSeed("system.feature.update", "Update features", "feature", "update"),
    PermissionSeed("system.plan.read", "Read plans", "plan", "read"),
    PermissionSeed("system.plan.create", "Create plans", "plan", "create"),
    PermissionSeed("system.plan.update", "Update plans", "plan", "update"),
    PermissionSeed("system.plan.assign_permission", "Assign plan permissions", "plan", "assign_permission"),
    PermissionSeed("system.subscription.read", "Read subscriptions", "subscription", "read"),
    PermissionSeed("system.subscription.create", "Create subscriptions", "subscription", "create"),
    PermissionSeed("system.subscription.update", "Update subscriptions", "subscription", "update"),
    PermissionSeed("system.menu.read", "Read menus", "menu", "read"),
    PermissionSeed("system.menu.create", "Create menus", "menu", "create"),
    PermissionSeed("system.menu.update", "Update menus", "menu", "update"),
    PermissionSeed("system.menu.delete", "Delete menus", "menu", "delete"),
    PermissionSeed("system.menu.assign_permission", "Assign menu permissions", "menu", "assign_permission"),
    PermissionSeed("system.session.read_own", "Read own sessions", "session", "read_own"),
    PermissionSeed("system.session.revoke_own", "Revoke own sessions", "session", "revoke_own"),
    PermissionSeed("system.profile.read_own", "Read own profile", "profile", "read_own"),
    PermissionSeed("system.profile.update_own", "Update own profile", "profile", "update_own"),
)


def validate_seed_definitions() -> None:
    role_codes = [role.code for role in SYSTEM_ROLES]
    permission_codes = [permission.code for permission in SYSTEM_PERMISSIONS]

    if len(role_codes) != len(set(role_codes)):
        raise ValueError("Duplicate role codes in seed definitions.")
    if len(permission_codes) != len(set(permission_codes)):
        raise ValueError("Duplicate permission codes in seed definitions.")

    permissions_by_code = set(permission_codes)
    missing_default_permissions = DEFAULT_USER_PERMISSION_CODES - permissions_by_code
    if missing_default_permissions:
        missing = ", ".join(sorted(missing_default_permissions))
        raise ValueError(f"Default user permissions are missing from seed definitions: {missing}")

    super_admin = next(role for role in SYSTEM_ROLES if role.code == SUPER_ADMIN_ROLE_CODE)
    default_user = next(role for role in SYSTEM_ROLES if role.code == DEFAULT_USER_ROLE_CODE)
    if not super_admin.grants_all_permissions:
        raise ValueError("super_admin role must grant all permissions.")
    if default_user.grants_all_permissions:
        raise ValueError("user role must not grant all permissions.")


async def upsert_role(session: AsyncSession, seed: RoleSeed) -> str:
    role = await session.scalar(select(Role).where(Role.code == seed.code))
    if role is None:
        session.add(
            Role(
                code=seed.code,
                name=seed.name,
                description=seed.description,
                is_system=seed.is_system,
                grants_all_permissions=seed.grants_all_permissions,
                is_active=seed.is_active,
            )
        )
        await session.flush()
        return "created"

    changes = {
        "name": seed.name,
        "description": seed.description,
        "is_system": seed.is_system,
        "grants_all_permissions": seed.grants_all_permissions,
        "is_active": seed.is_active,
    }
    updated = False
    for field_name, value in changes.items():
        if getattr(role, field_name) != value:
            setattr(role, field_name, value)
            updated = True
    if updated:
        await session.flush()
        return "updated"
    return "skipped"


async def upsert_permission(session: AsyncSession, seed: PermissionSeed) -> str:
    permission = await session.scalar(select(Permission).where(Permission.code == seed.code))
    if permission is None:
        session.add(
            Permission(
                code=seed.code,
                name=seed.name,
                description=seed.description,
                resource=seed.resource,
                action=seed.action,
                product_id=None,
                feature_id=None,
                is_active=seed.is_active,
            )
        )
        await session.flush()
        return "created"

    changes = {
        "name": seed.name,
        "description": seed.description,
        "resource": seed.resource,
        "action": seed.action,
        "product_id": None,
        "feature_id": None,
        "is_active": seed.is_active,
    }
    updated = False
    for field_name, value in changes.items():
        if getattr(permission, field_name) != value:
            setattr(permission, field_name, value)
            updated = True
    if updated:
        await session.flush()
        return "updated"
    return "skipped"


async def ensure_role_permissions(session: AsyncSession, role_code: str, permission_codes: set[str]) -> dict[str, int]:
    role = await session.scalar(select(Role).where(Role.code == role_code))
    if role is None:
        raise RuntimeError(f"Required role is missing: {role_code}")

    permissions = (
        await session.scalars(select(Permission).where(Permission.code.in_(permission_codes)))
    ).all()
    permissions_by_code = {permission.code: permission for permission in permissions}
    missing_permissions = permission_codes - set(permissions_by_code)
    if missing_permissions:
        missing = ", ".join(sorted(missing_permissions))
        raise RuntimeError(f"Required permissions are missing: {missing}")

    created = 0
    skipped = 0
    for permission_code in sorted(permission_codes):
        permission = permissions_by_code[permission_code]
        existing = await session.get(RolePermission, (role.id, permission.id))
        if existing is not None:
            skipped += 1
            continue
        session.add(RolePermission(role_id=role.id, permission_id=permission.id))
        created += 1

    if created:
        await session.flush()

    return {"created": created, "skipped": skipped}


async def ensure_core_seed(session: AsyncSession) -> dict[str, dict[str, int]]:
    validate_seed_definitions()

    summary = {
        "roles": {"created": 0, "updated": 0, "skipped": 0},
        "permissions": {"created": 0, "updated": 0, "skipped": 0},
        "user_role_permissions": {"created": 0, "skipped": 0},
    }

    for role_seed in SYSTEM_ROLES:
        result = await upsert_role(session, role_seed)
        summary["roles"][result] += 1

    for permission_seed in SYSTEM_PERMISSIONS:
        result = await upsert_permission(session, permission_seed)
        summary["permissions"][result] += 1

    mapping_summary = await ensure_role_permissions(
        session,
        DEFAULT_USER_ROLE_CODE,
        DEFAULT_USER_PERMISSION_CODES,
    )
    summary["user_role_permissions"].update(mapping_summary)
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Seed core roles and permissions.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate seed definitions without opening a DB session.",
    )
    return parser


async def run(dry_run: bool = False) -> int:
    validate_seed_definitions()
    if dry_run:
        print(
            "Seed definitions ok: "
            f"{len(SYSTEM_ROLES)} roles, {len(SYSTEM_PERMISSIONS)} permissions, "
            f"{len(DEFAULT_USER_PERMISSION_CODES)} default user permission mappings."
        )
        return 0

    async with cli_session() as session:
        async with session.begin():
            summary = await ensure_core_seed(session)

    print(
        "Core seed completed: "
        f"roles={summary['roles']}, "
        f"permissions={summary['permissions']}, "
        f"user_role_permissions={summary['user_role_permissions']}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return asyncio.run(run(dry_run=args.dry_run))
    except Exception as exc:
        logger.error("Core seed failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

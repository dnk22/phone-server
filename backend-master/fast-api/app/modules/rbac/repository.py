from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Plan, PlanPermission, Product
from app.modules.rbac.models import Permission, Role, RolePermission, UserPermission, UserRole
from app.modules.subscription.models import UserSubscription
from app.shared.enums import PermissionEffect, SubscriptionStatus


async def get_role_by_code(session: AsyncSession, code: str) -> Role | None:
    return await session.scalar(select(Role).where(Role.code == code))


async def get_permission_by_code(session: AsyncSession, code: str) -> Permission | None:
    return await session.scalar(select(Permission).where(Permission.code == code))


async def permission_code_exists_and_active(session: AsyncSession, code: str) -> bool:
    statement = select(
        exists().where(
            Permission.code == code,
            Permission.is_active.is_(True),
        )
    )
    return bool(await session.scalar(statement))


def _active_window(starts_at: object, expires_at: object, now: datetime) -> object:
    return and_(
        or_(starts_at.is_(None), starts_at <= now),
        or_(expires_at.is_(None), expires_at > now),
    )


async def get_active_user_roles(
    session: AsyncSession,
    *,
    user_id: UUID,
    now: datetime,
) -> list[Role]:
    statement = (
        select(Role)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(
            UserRole.user_id == user_id,
            Role.is_active.is_(True),
            _active_window(UserRole.starts_at, UserRole.expires_at, now),
        )
    )
    return list(await session.scalars(statement))


async def user_has_grants_all_role(
    session: AsyncSession,
    *,
    user_id: UUID,
    now: datetime,
) -> bool:
    role_exists = (
        select(UserRole.user_id)
        .select_from(UserRole)
        .join(Role, UserRole.role_id == Role.id)
        .where(
            UserRole.user_id == user_id,
            Role.is_active.is_(True),
            Role.grants_all_permissions.is_(True),
            _active_window(UserRole.starts_at, UserRole.expires_at, now),
        )
        .exists()
    )
    statement = select(role_exists)
    return bool(await session.scalar(statement))


async def get_all_active_permission_codes(session: AsyncSession) -> set[str]:
    statement = select(Permission.code).where(Permission.is_active.is_(True))
    return set(await session.scalars(statement))


async def get_role_permission_codes(
    session: AsyncSession,
    *,
    user_id: UUID,
    now: datetime,
) -> set[str]:
    statement = (
        select(Permission.code)
        .select_from(UserRole)
        .join(Role, UserRole.role_id == Role.id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            UserRole.user_id == user_id,
            Role.is_active.is_(True),
            Permission.is_active.is_(True),
            _active_window(UserRole.starts_at, UserRole.expires_at, now),
        )
    )
    return set(await session.scalars(statement))


async def get_plan_permission_codes(
    session: AsyncSession,
    *,
    user_id: UUID,
    now: datetime,
) -> set[str]:
    statement = (
        select(Permission.code)
        .select_from(UserSubscription)
        .join(Product, Product.id == UserSubscription.product_id)
        .join(Plan, Plan.id == UserSubscription.plan_id)
        .join(PlanPermission, PlanPermission.plan_id == Plan.id)
        .join(Permission, Permission.id == PlanPermission.permission_id)
        .where(
            UserSubscription.user_id == user_id,
            UserSubscription.status == SubscriptionStatus.ACTIVE.value,
            UserSubscription.starts_at <= now,
            or_(UserSubscription.expires_at.is_(None), UserSubscription.expires_at > now),
            Product.is_active.is_(True),
            Plan.is_active.is_(True),
            Permission.is_active.is_(True),
        )
    )
    return set(await session.scalars(statement))


async def get_user_permission_overrides(
    session: AsyncSession,
    *,
    user_id: UUID,
    now: datetime,
) -> tuple[set[str], set[str]]:
    statement = (
        select(Permission.code, UserPermission.effect)
        .select_from(UserPermission)
        .join(Permission, Permission.id == UserPermission.permission_id)
        .where(
            UserPermission.user_id == user_id,
            Permission.is_active.is_(True),
            _active_window(UserPermission.starts_at, UserPermission.expires_at, now),
        )
    )
    rows = await session.execute(statement)
    allow_codes: set[str] = set()
    deny_codes: set[str] = set()
    for code, effect in rows:
        if effect == PermissionEffect.DENY.value:
            deny_codes.add(code)
        elif effect == PermissionEffect.ALLOW.value:
            allow_codes.add(code)
    return allow_codes, deny_codes


async def assign_role_to_user(
    session: AsyncSession,
    *,
    user_id: UUID,
    role_id: UUID,
    assigned_by: UUID | None = None,
) -> UserRole:
    existing = await session.get(UserRole, (user_id, role_id))
    if existing is not None:
        return existing

    user_role = UserRole(
        user_id=user_id,
        role_id=role_id,
        assigned_by=assigned_by,
        starts_at=None,
        expires_at=None,
    )
    session.add(user_role)
    await session.flush()
    return user_role

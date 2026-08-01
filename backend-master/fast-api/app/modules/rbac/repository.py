from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, asc, delete, desc, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Feature, Plan, PlanPermission, Product
from app.modules.rbac.models import Permission, Role, RolePermission, UserPermission, UserRole
from app.modules.subscription.models import UserSubscription
from app.shared.enums import PermissionEffect, SubscriptionStatus


async def get_role_by_code(session: AsyncSession, code: str) -> Role | None:
    return await session.scalar(select(Role).where(Role.code == code))


async def get_role_by_id(session: AsyncSession, role_id: UUID) -> Role | None:
    return await session.get(Role, role_id)


async def get_permission_by_code(session: AsyncSession, code: str) -> Permission | None:
    return await session.scalar(select(Permission).where(Permission.code == code))


async def get_permission_by_id(session: AsyncSession, permission_id: UUID) -> Permission | None:
    return await session.get(Permission, permission_id)


async def permission_code_exists_and_active(session: AsyncSession, code: str) -> bool:
    statement = select(
        exists().where(
            Permission.code == code,
            Permission.is_active.is_(True),
        )
    )
    return bool(await session.scalar(statement))


def _search_pattern(search: str) -> str:
    return "%" + search.replace("%", "\\%").replace("_", "\\_") + "%"


def _role_filter_conditions(
    *,
    search: str | None,
    is_active: bool | None,
    is_system: bool | None,
) -> list[object]:
    conditions: list[object] = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(or_(Role.code.ilike(pattern, escape="\\"), Role.name.ilike(pattern, escape="\\")))
    if is_active is not None:
        conditions.append(Role.is_active.is_(is_active))
    if is_system is not None:
        conditions.append(Role.is_system.is_(is_system))
    return conditions


def _permission_filter_conditions(
    *,
    search: str | None,
    is_active: bool | None,
    product_id: UUID | None,
    feature_id: UUID | None,
    resource: str | None,
    action: str | None,
) -> list[object]:
    conditions: list[object] = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(
            or_(
                Permission.code.ilike(pattern, escape="\\"),
                Permission.name.ilike(pattern, escape="\\"),
                Permission.resource.ilike(pattern, escape="\\"),
                Permission.action.ilike(pattern, escape="\\"),
            )
        )
    if is_active is not None:
        conditions.append(Permission.is_active.is_(is_active))
    if product_id is not None:
        conditions.append(Permission.product_id == product_id)
    if feature_id is not None:
        conditions.append(Permission.feature_id == feature_id)
    if resource:
        conditions.append(Permission.resource == resource)
    if action:
        conditions.append(Permission.action == action)
    return conditions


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


async def get_roles_by_ids(session: AsyncSession, role_ids: set[UUID]) -> list[Role]:
    if not role_ids:
        return []
    statement = select(Role).where(Role.id.in_(role_ids))
    return list(await session.scalars(statement))


async def get_permissions_by_ids(session: AsyncSession, permission_ids: set[UUID]) -> list[Permission]:
    if not permission_ids:
        return []
    statement = select(Permission).where(Permission.id.in_(permission_ids))
    return list(await session.scalars(statement))


async def list_roles(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    is_active: bool | None,
    is_system: bool | None,
) -> list[Role]:
    statement = (
        select(Role)
        .where(*_role_filter_conditions(search=search, is_active=is_active, is_system=is_system))
        .order_by(desc(Role.is_system), asc(Role.name), asc(Role.code))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(await session.scalars(statement))


async def count_roles(
    session: AsyncSession,
    *,
    search: str | None,
    is_active: bool | None,
    is_system: bool | None,
) -> int:
    statement = select(func.count(Role.id)).where(
        *_role_filter_conditions(search=search, is_active=is_active, is_system=is_system)
    )
    return int(await session.scalar(statement) or 0)


async def create_role(
    session: AsyncSession,
    *,
    code: str,
    name: str,
    description: str | None,
    is_active: bool,
) -> Role:
    role = Role(
        code=code,
        name=name,
        description=description,
        is_active=is_active,
        is_system=False,
        grants_all_permissions=False,
    )
    session.add(role)
    await session.flush()
    return role


async def update_role(
    session: AsyncSession,
    role: Role,
    *,
    name: str | None = None,
    description: str | None = None,
    is_active: bool | None = None,
    update_description: bool = False,
) -> Role:
    if name is not None:
        role.name = name
    if update_description:
        role.description = description
    if is_active is not None:
        role.is_active = is_active
    await session.flush()
    return role


async def delete_role(session: AsyncSession, role: Role) -> None:
    await session.delete(role)
    await session.flush()


async def role_has_user_assignments(session: AsyncSession, *, role_id: UUID) -> bool:
    statement = select(exists().where(UserRole.role_id == role_id))
    return bool(await session.scalar(statement))


async def count_role_permissions(session: AsyncSession, *, role_id: UUID) -> int:
    statement = select(func.count(RolePermission.permission_id)).where(RolePermission.role_id == role_id)
    return int(await session.scalar(statement) or 0)


async def count_role_user_assignments(session: AsyncSession, *, role_id: UUID) -> int:
    statement = select(func.count(UserRole.user_id)).where(UserRole.role_id == role_id)
    return int(await session.scalar(statement) or 0)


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


async def list_role_permissions(session: AsyncSession, *, role_id: UUID) -> list[tuple[RolePermission, Permission]]:
    statement = (
        select(RolePermission, Permission)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(RolePermission.role_id == role_id)
        .order_by(Permission.code)
    )
    return list((await session.execute(statement)).all())


async def replace_role_permissions(
    session: AsyncSession,
    *,
    role_id: UUID,
    permission_ids: set[UUID],
) -> None:
    await session.execute(delete(RolePermission).where(RolePermission.role_id == role_id))
    for permission_id in permission_ids:
        session.add(RolePermission(role_id=role_id, permission_id=permission_id))
    await session.flush()


async def list_permissions(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    is_active: bool | None,
    product_id: UUID | None,
    feature_id: UUID | None,
    resource: str | None,
    action: str | None,
) -> list[Permission]:
    statement = (
        select(Permission)
        .where(
            *_permission_filter_conditions(
                search=search,
                is_active=is_active,
                product_id=product_id,
                feature_id=feature_id,
                resource=resource,
                action=action,
            )
        )
        .order_by(asc(Permission.code), asc(Permission.name))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(await session.scalars(statement))


async def count_permissions(
    session: AsyncSession,
    *,
    search: str | None,
    is_active: bool | None,
    product_id: UUID | None,
    feature_id: UUID | None,
    resource: str | None,
    action: str | None,
) -> int:
    statement = select(func.count(Permission.id)).where(
        *_permission_filter_conditions(
            search=search,
            is_active=is_active,
            product_id=product_id,
            feature_id=feature_id,
            resource=resource,
            action=action,
        )
    )
    return int(await session.scalar(statement) or 0)


async def create_permission(
    session: AsyncSession,
    *,
    code: str,
    name: str,
    description: str | None,
    resource: str,
    action: str,
    is_active: bool,
    product_id: UUID | None,
    feature_id: UUID | None,
) -> Permission:
    permission = Permission(
        code=code,
        name=name,
        description=description,
        resource=resource,
        action=action,
        is_active=is_active,
        product_id=product_id,
        feature_id=feature_id,
    )
    session.add(permission)
    await session.flush()
    return permission


async def update_permission(
    session: AsyncSession,
    permission: Permission,
    *,
    name: str | None = None,
    description: str | None = None,
    resource: str | None = None,
    action: str | None = None,
    is_active: bool | None = None,
    product_id: UUID | None = None,
    feature_id: UUID | None = None,
    update_product_id: bool = False,
    update_feature_id: bool = False,
    update_description: bool = False,
) -> Permission:
    if name is not None:
        permission.name = name
    if update_description:
        permission.description = description
    if resource is not None:
        permission.resource = resource
    if action is not None:
        permission.action = action
    if is_active is not None:
        permission.is_active = is_active
    if update_product_id:
        permission.product_id = product_id
    if update_feature_id:
        permission.feature_id = feature_id
    await session.flush()
    return permission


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
        .outerjoin(Feature, Feature.id == Permission.feature_id)
        .where(
            UserSubscription.user_id == user_id,
            UserSubscription.status == SubscriptionStatus.ACTIVE.value,
            UserSubscription.starts_at <= now,
            or_(UserSubscription.expires_at.is_(None), UserSubscription.expires_at > now),
            Product.is_active.is_(True),
            Plan.is_active.is_(True),
            Permission.is_active.is_(True),
            or_(Permission.feature_id.is_(None), Feature.is_active.is_(True)),
        )
    )
    return set(await session.scalars(statement))


async def get_plan_permission_codes_by_plan_ids(
    session: AsyncSession,
    *,
    plan_ids: set[UUID],
) -> set[str]:
    if not plan_ids:
        return set()
    statement = (
        select(Permission.code)
        .select_from(PlanPermission)
        .join(Plan, Plan.id == PlanPermission.plan_id)
        .join(Product, Product.id == Plan.product_id)
        .join(Permission, Permission.id == PlanPermission.permission_id)
        .outerjoin(Feature, Feature.id == Permission.feature_id)
        .where(
            PlanPermission.plan_id.in_(plan_ids),
            Product.is_active.is_(True),
            Plan.is_active.is_(True),
            Permission.is_active.is_(True),
            or_(Permission.feature_id.is_(None), Feature.is_active.is_(True)),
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

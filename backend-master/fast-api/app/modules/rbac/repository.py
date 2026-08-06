from __future__ import annotations

from uuid import UUID

from sqlalchemy import asc, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Plan, PlanPermission, Product
from app.modules.rbac.models import Permission


async def get_permission_by_code(session: AsyncSession, code: str) -> Permission | None:
    return await session.scalar(select(Permission).where(Permission.code == code))


async def get_permission_by_id(session: AsyncSession, permission_id: UUID) -> Permission | None:
    return await session.get(Permission, permission_id)


async def get_permissions_by_ids(session: AsyncSession, permission_ids: set[UUID]) -> list[Permission]:
    if not permission_ids:
        return []
    statement = select(Permission).where(Permission.id.in_(permission_ids))
    return list(await session.scalars(statement))


async def list_all_permissions(session: AsyncSession) -> list[Permission]:
    return list(await session.scalars(select(Permission).order_by(asc(Permission.code))))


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


def _permission_filter_conditions(
    *,
    search: str | None,
    is_active: bool | None,
    product_id: UUID | None,
) -> list[object]:
    conditions: list[object] = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(
            or_(
                Permission.code.ilike(pattern, escape="\\"),
                Permission.name.ilike(pattern, escape="\\"),
            )
        )
    if is_active is not None:
        conditions.append(Permission.is_active.is_(is_active))
    if product_id is not None:
        conditions.append(Permission.product_id == product_id)
    return conditions


async def list_permissions(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    is_active: bool | None,
    product_id: UUID | None,
) -> list[Permission]:
    statement = (
        select(Permission)
        .where(
            *_permission_filter_conditions(
                search=search,
                is_active=is_active,
                product_id=product_id,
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
) -> int:
    statement = select(func.count(Permission.id)).where(
        *_permission_filter_conditions(
            search=search,
            is_active=is_active,
            product_id=product_id,
        )
    )
    return int(await session.scalar(statement) or 0)


async def create_permission(
    session: AsyncSession,
    *,
    code: str,
    name: str,
    description: str | None,
    is_active: bool,
    product_id: UUID,
) -> Permission:
    permission = Permission(
        code=code,
        name=name,
        description=description,
        is_active=is_active,
        product_id=product_id,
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
    product_id: UUID | None = None,
    update_product_id: bool = False,
    update_description: bool = False,
) -> Permission:
    if name is not None:
        permission.name = name
    if update_description:
        permission.description = description
    if update_product_id:
        permission.product_id = product_id
    await session.flush()
    return permission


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
        .where(
            PlanPermission.plan_id.in_(plan_ids),
            Product.is_active.is_(True),
            Plan.is_active.is_(True),
            Permission.is_active.is_(True),
        )
    )
    return set(await session.scalars(statement))

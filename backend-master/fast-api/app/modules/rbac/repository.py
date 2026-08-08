from __future__ import annotations

from uuid import UUID

from sqlalchemy import asc, exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Feature, Plan, PlanPermission, Product
from app.modules.rbac.models import Permission


async def get_permission_by_code(session: AsyncSession, code: str) -> Permission | None:
    return await session.scalar(select(Permission).where(Permission.code == code))


async def get_permissions_by_codes(session: AsyncSession, permission_codes: set[str]) -> list[Permission]:
    if not permission_codes:
        return []
    return list(await session.scalars(select(Permission).where(Permission.code.in_(permission_codes)).order_by(Permission.code)))


async def get_permissions_with_features_by_codes(
    session: AsyncSession,
    permission_codes: set[str],
) -> list[tuple[Permission, Feature]]:
    if not permission_codes:
        return []
    statement = select(Permission, Feature).join(Feature, Feature.code == Permission.feature_code).where(Permission.code.in_(permission_codes)).order_by(Permission.code)
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def resolve_permissions_by_product_code(
    session: AsyncSession,
    product_code: str,
) -> tuple[Product, list[tuple[Permission, Feature]]] | None:
    statement = (
        select(Product, Permission, Feature)
        .outerjoin(Feature, Feature.product_code == Product.code)
        .outerjoin(Permission, Permission.feature_code == Feature.code)
        .where(Product.code == product_code)
        .order_by(Feature.name, Feature.code, Permission.name, Permission.code)
    )
    rows = (await session.execute(statement)).all()
    if not rows:
        return None
    return rows[0][0], [
        (row[1], row[2])
        for row in rows
        if row[1] is not None and row[2] is not None
    ]


async def list_all_permissions(session: AsyncSession) -> list[Permission]:
    return list(await session.scalars(select(Permission).order_by(asc(Permission.code))))


async def list_all_permissions_with_features(session: AsyncSession) -> list[tuple[Permission, Feature]]:
    statement = select(Permission, Feature).join(Feature, Feature.code == Permission.feature_code).order_by(Permission.code)
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def permission_code_exists_and_active(session: AsyncSession, code: str) -> bool:
    return bool(await session.scalar(select(exists().where(Permission.code == code, Permission.is_active.is_(True)))))


async def create_permission(
    session: AsyncSession,
    *,
    code: str,
    name: str,
    description: str | None,
    is_active: bool,
    feature_code: str,
) -> Permission:
    permission = Permission(code=code, name=name, description=description, is_active=is_active, feature_code=feature_code)
    session.add(permission)
    await session.flush()
    return permission


async def update_permission(session: AsyncSession, permission: Permission, values: dict[str, object]) -> Permission:
    for key, value in values.items():
        setattr(permission, key, value)
    await session.flush()
    return permission


async def get_plan_permission_codes_by_plan_ids(session: AsyncSession, *, plan_ids: set[UUID]) -> set[str]:
    if not plan_ids:
        return set()
    statement = (
        select(PlanPermission.permission_code)
        .join(Plan, Plan.id == PlanPermission.plan_id)
        .join(Product, Product.code == Plan.product_code)
        .join(Permission, Permission.code == PlanPermission.permission_code)
        .join(Feature, Feature.code == Permission.feature_code)
        .where(
            PlanPermission.plan_id.in_(plan_ids),
            Product.is_active.is_(True),
            Feature.is_active.is_(True),
            Plan.is_active.is_(True),
            Permission.is_active.is_(True),
        )
    )
    return set(await session.scalars(statement))


async def get_feature_codes_for_permission_codes(session: AsyncSession, permission_codes: set[str]) -> set[str]:
    if not permission_codes:
        return set()
    statement = select(Permission.feature_code).where(Permission.code.in_(permission_codes), Permission.is_active.is_(True))
    return set(await session.scalars(statement))

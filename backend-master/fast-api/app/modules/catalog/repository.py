from __future__ import annotations

from uuid import UUID

from sqlalchemy import asc, delete, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Feature, Plan, PlanPermission, Product
from app.modules.rbac.models import Permission


def _search_pattern(search: str) -> str:
    return "%" + search.replace("%", "\\%").replace("_", "\\_") + "%"


async def get_product_by_id(session: AsyncSession, product_id: UUID) -> Product | None:
    return await session.get(Product, product_id)


async def get_product_by_code(session: AsyncSession, code: str) -> Product | None:
    return await session.scalar(select(Product).where(Product.code == code))


async def list_products(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    is_active: bool | None,
    is_registration_enabled: bool | None,
    sort_by: str,
    sort_order: str,
) -> list[Product]:
    conditions = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(or_(Product.code.ilike(pattern, escape="\\"), Product.name.ilike(pattern, escape="\\"), Product.description.ilike(pattern, escape="\\")))
    if is_active is not None:
        conditions.append(Product.is_active.is_(is_active))
    if is_registration_enabled is not None:
        conditions.append(Product.is_registration_enabled.is_(is_registration_enabled))
    columns = {"sort_order": Product.sort_order, "name": Product.name, "created_at": Product.created_at}
    primary = asc(columns[sort_by]) if sort_order == "asc" else desc(columns[sort_by])
    statement = select(Product).where(*conditions).order_by(primary, asc(Product.name)).offset((page - 1) * page_size).limit(page_size)
    return list(await session.scalars(statement))


async def count_products(
    session: AsyncSession,
    *,
    search: str | None,
    is_active: bool | None,
    is_registration_enabled: bool | None,
) -> int:
    conditions = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(or_(Product.code.ilike(pattern, escape="\\"), Product.name.ilike(pattern, escape="\\"), Product.description.ilike(pattern, escape="\\")))
    if is_active is not None:
        conditions.append(Product.is_active.is_(is_active))
    if is_registration_enabled is not None:
        conditions.append(Product.is_registration_enabled.is_(is_registration_enabled))
    return int(await session.scalar(select(func.count(Product.id)).where(*conditions)) or 0)


async def create_product(session: AsyncSession, product: Product) -> Product:
    session.add(product)
    await session.flush()
    return product


async def update_product(session: AsyncSession, product: Product, values: dict[str, object]) -> Product:
    for key, value in values.items():
        setattr(product, key, value)
    await session.flush()
    return product


async def get_product_detail_counts(session: AsyncSession, product_id: UUID) -> tuple[int, int, UUID | None]:
    feature_count = int(await session.scalar(select(func.count(Feature.id)).where(Feature.product_id == product_id)) or 0)
    plan_count = int(await session.scalar(select(func.count(Plan.id)).where(Plan.product_id == product_id)) or 0)
    default_plan_id = await session.scalar(select(Plan.id).where(Plan.product_id == product_id, Plan.is_default.is_(True)))
    return feature_count, plan_count, default_plan_id


async def get_feature_by_id(session: AsyncSession, feature_id: UUID) -> Feature | None:
    return await session.get(Feature, feature_id)


async def get_feature_by_product_and_code(session: AsyncSession, *, product_id: UUID, code: str) -> Feature | None:
    return await session.scalar(select(Feature).where(Feature.product_id == product_id, Feature.code == code))


async def list_features(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    product_id: UUID | None,
    is_active: bool | None,
    sort_by: str,
    sort_order: str,
) -> list[Feature]:
    conditions = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(or_(Feature.code.ilike(pattern, escape="\\"), Feature.name.ilike(pattern, escape="\\"), Feature.description.ilike(pattern, escape="\\")))
    if product_id is not None:
        conditions.append(Feature.product_id == product_id)
    if is_active is not None:
        conditions.append(Feature.is_active.is_(is_active))
    columns = {"name": Feature.name, "created_at": Feature.created_at}
    primary = asc(columns[sort_by]) if sort_order == "asc" else desc(columns[sort_by])
    statement = select(Feature).where(*conditions).order_by(primary, asc(Feature.code)).offset((page - 1) * page_size).limit(page_size)
    return list(await session.scalars(statement))


async def count_features(
    session: AsyncSession,
    *,
    search: str | None,
    product_id: UUID | None,
    is_active: bool | None,
) -> int:
    conditions = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(or_(Feature.code.ilike(pattern, escape="\\"), Feature.name.ilike(pattern, escape="\\"), Feature.description.ilike(pattern, escape="\\")))
    if product_id is not None:
        conditions.append(Feature.product_id == product_id)
    if is_active is not None:
        conditions.append(Feature.is_active.is_(is_active))
    return int(await session.scalar(select(func.count(Feature.id)).where(*conditions)) or 0)


async def create_feature(session: AsyncSession, feature: Feature) -> Feature:
    session.add(feature)
    await session.flush()
    return feature


async def update_feature(session: AsyncSession, feature: Feature, values: dict[str, object]) -> Feature:
    for key, value in values.items():
        setattr(feature, key, value)
    await session.flush()
    return feature


async def get_plan_by_id(session: AsyncSession, plan_id: UUID) -> Plan | None:
    return await session.get(Plan, plan_id)


async def get_plan_by_product_and_code(session: AsyncSession, *, product_id: UUID, code: str) -> Plan | None:
    return await session.scalar(select(Plan).where(Plan.product_id == product_id, Plan.code == code))


async def get_default_plan_for_product(session: AsyncSession, *, product_id: UUID, active_only: bool = False) -> Plan | None:
    statement = select(Plan).where(Plan.product_id == product_id, Plan.is_default.is_(True))
    if active_only:
        statement = statement.where(Plan.is_active.is_(True))
    return await session.scalar(statement)


async def get_other_default_plan(
    session: AsyncSession,
    *,
    product_id: UUID,
    exclude_plan_id: UUID | None = None,
) -> Plan | None:
    statement = select(Plan).where(
        Plan.product_id == product_id,
        Plan.is_default.is_(True),
    )
    if exclude_plan_id is not None:
        statement = statement.where(Plan.id != exclude_plan_id)
    return await session.scalar(statement.limit(1))


async def list_plans(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    product_id: UUID | None,
    is_active: bool | None,
    is_default: bool | None,
    is_paid: bool | None,
    sort_by: str,
    sort_order: str,
) -> list[tuple[Plan, Product]]:
    conditions = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(or_(Plan.code.ilike(pattern, escape="\\"), Plan.name.ilike(pattern, escape="\\"), Plan.description.ilike(pattern, escape="\\")))
    if product_id is not None:
        conditions.append(Plan.product_id == product_id)
    if is_active is not None:
        conditions.append(Plan.is_active.is_(is_active))
    if is_default is not None:
        conditions.append(Plan.is_default.is_(is_default))
    if is_paid is not None:
        conditions.append(Plan.is_paid.is_(is_paid))
    columns = {"sort_order": Plan.sort_order, "price_amount": Plan.price_amount, "created_at": Plan.created_at, "name": Plan.name}
    primary = asc(columns[sort_by]) if sort_order == "asc" else desc(columns[sort_by])
    statement = (
        select(Plan, Product)
        .join(Product, Product.id == Plan.product_id)
        .where(*conditions)
        .order_by(primary, asc(Plan.name))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def count_plans(session: AsyncSession, **filters: object) -> int:
    conditions = []
    search = filters.get("search")
    if isinstance(search, str) and search:
        pattern = _search_pattern(search)
        conditions.append(or_(Plan.code.ilike(pattern, escape="\\"), Plan.name.ilike(pattern, escape="\\"), Plan.description.ilike(pattern, escape="\\")))
    for field_name in ("product_id", "is_active", "is_default", "is_paid"):
        value = filters.get(field_name)
        if value is not None:
            column = getattr(Plan, field_name)
            conditions.append(column.is_(value) if isinstance(value, bool) else column == value)
    return int(await session.scalar(select(func.count(Plan.id)).where(*conditions)) or 0)


async def create_plan(session: AsyncSession, plan: Plan) -> Plan:
    session.add(plan)
    await session.flush()
    return plan


async def update_plan(session: AsyncSession, plan: Plan, values: dict[str, object]) -> Plan:
    for key, value in values.items():
        setattr(plan, key, value)
    await session.flush()
    return plan


async def list_plan_permissions(session: AsyncSession, *, plan_id: UUID) -> list[tuple[PlanPermission, Permission]]:
    statement = select(PlanPermission, Permission).join(Permission, Permission.id == PlanPermission.permission_id).where(PlanPermission.plan_id == plan_id).order_by(Permission.code)
    return list((await session.execute(statement)).all())


async def list_plan_permissions_by_plan_ids(
    session: AsyncSession,
    *,
    plan_ids: set[UUID],
) -> list[tuple[PlanPermission, Permission]]:
    if not plan_ids:
        return []
    statement = (
        select(PlanPermission, Permission)
        .join(Permission, Permission.id == PlanPermission.permission_id)
        .where(PlanPermission.plan_id.in_(plan_ids))
        .order_by(PlanPermission.plan_id, Permission.code)
    )
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def replace_plan_permissions(session: AsyncSession, *, plan_id: UUID, permission_ids: set[UUID]) -> None:
    await session.execute(delete(PlanPermission).where(PlanPermission.plan_id == plan_id))
    for permission_id in permission_ids:
        session.add(PlanPermission(plan_id=plan_id, permission_id=permission_id))
    await session.flush()


async def list_public_products(session: AsyncSession) -> list[tuple[Product, Plan]]:
    statement = select(Product, Plan).join(Plan, Plan.product_id == Product.id).where(Product.is_active.is_(True), Product.is_registration_enabled.is_(True), Plan.is_default.is_(True), Plan.is_active.is_(True)).order_by(Product.sort_order, Product.name)
    return list((await session.execute(statement)).all())


async def get_public_product_by_code(session: AsyncSession, code: str) -> Product | None:
    return await session.scalar(select(Product).where(Product.code == code, Product.is_active.is_(True), Product.is_registration_enabled.is_(True)))


async def list_active_plans_for_product(session: AsyncSession, *, product_id: UUID) -> list[Plan]:
    return list(await session.scalars(select(Plan).where(Plan.product_id == product_id, Plan.is_active.is_(True)).order_by(Plan.sort_order, Plan.name)))

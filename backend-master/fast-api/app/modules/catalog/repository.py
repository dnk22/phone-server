from __future__ import annotations

from uuid import UUID

from sqlalchemy import asc, delete, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Feature, Plan, PlanPermission, Product
from app.modules.rbac.models import Permission


def _search_pattern(search: str) -> str:
    return "%" + search.replace("%", "\\%").replace("_", "\\_") + "%"


async def get_product_by_id(session: AsyncSession, product_id: UUID) -> Product | None:
    return await session.get(Product, product_id)


async def get_product_by_code(session: AsyncSession, code: str) -> Product | None:
    return await session.scalar(select(Product).where(Product.code == code))


async def list_all_products(session: AsyncSession) -> list[Product]:
    return list(await session.scalars(select(Product).order_by(Product.code)))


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
    conditions: list[object] = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(or_(Product.code.ilike(pattern, escape="\\"), Product.name.ilike(pattern, escape="\\"), Product.description.ilike(pattern, escape="\\")))
    if is_active is not None:
        conditions.append(Product.is_active.is_(is_active))
    if is_registration_enabled is not None:
        conditions.append(Product.is_registration_enabled.is_(is_registration_enabled))
    columns = {"sort_order": Product.sort_order, "name": Product.name, "created_at": Product.created_at}
    primary = asc(columns[sort_by]) if sort_order == "asc" else desc(columns[sort_by])
    statement = select(Product).where(*conditions).order_by(primary, Product.name).offset((page - 1) * page_size).limit(page_size)
    return list(await session.scalars(statement))


async def count_products(session: AsyncSession, *, search: str | None, is_active: bool | None, is_registration_enabled: bool | None) -> int:
    conditions: list[object] = []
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


async def get_product_detail_counts(session: AsyncSession, product_code: str) -> tuple[int, int, UUID | None]:
    feature_count = int(await session.scalar(select(func.count(Feature.id)).where(Feature.product_code == product_code)) or 0)
    plan_count = int(await session.scalar(select(func.count(Plan.id)).where(Plan.product_code == product_code)) or 0)
    default_plan_id = await session.scalar(select(Plan.id).where(Plan.product_code == product_code, Plan.is_default.is_(True)))
    return feature_count, plan_count, default_plan_id


def _feature_conditions(*, search: str | None, product_code: str | None, is_active: bool | None) -> list[object]:
    conditions: list[object] = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(or_(Feature.code.ilike(pattern, escape="\\"), Feature.name.ilike(pattern, escape="\\"), Feature.description.ilike(pattern, escape="\\")))
    if product_code is not None:
        conditions.append(Feature.product_code == product_code)
    if is_active is not None:
        conditions.append(Feature.is_active.is_(is_active))
    return conditions


async def get_feature_by_code(session: AsyncSession, code: str) -> Feature | None:
    return await session.scalar(select(Feature).where(Feature.code == code))


async def get_feature_with_product_by_code(session: AsyncSession, code: str) -> tuple[Feature, Product] | None:
    row = (await session.execute(select(Feature, Product).join(Product, Product.code == Feature.product_code).where(Feature.code == code))).one_or_none()
    return (row[0], row[1]) if row else None


async def list_all_features(session: AsyncSession) -> list[Feature]:
    return list(await session.scalars(select(Feature).order_by(Feature.code)))


async def list_features(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    product_code: str | None,
    is_active: bool | None,
    sort_by: str,
    sort_order: str,
) -> list[tuple[Feature, Product, int]]:
    columns = {"name": Feature.name, "created_at": Feature.created_at}
    primary = asc(columns[sort_by]) if sort_order == "asc" else desc(columns[sort_by])
    permission_count = (
        select(func.count(Permission.code))
        .where(Permission.feature_code == Feature.code)
        .correlate(Feature)
        .scalar_subquery()
    )
    statement = (
        select(Feature, Product, permission_count.label("permission_count"))
        .join(Product, Product.code == Feature.product_code)
        .where(*_feature_conditions(search=search, product_code=product_code, is_active=is_active))
        .order_by(primary, Feature.code)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [(row[0], row[1], int(row[2])) for row in (await session.execute(statement)).all()]


async def count_features(session: AsyncSession, *, search: str | None, product_code: str | None, is_active: bool | None) -> int:
    return int(await session.scalar(select(func.count(Feature.id)).where(*_feature_conditions(search=search, product_code=product_code, is_active=is_active))) or 0)


async def create_feature(session: AsyncSession, feature: Feature) -> Feature:
    session.add(feature)
    await session.flush()
    return feature


async def update_feature(session: AsyncSession, feature: Feature, values: dict[str, object]) -> Feature:
    for key, value in values.items():
        setattr(feature, key, value)
    await session.flush()
    return feature


async def list_permissions_for_feature_codes(session: AsyncSession, feature_codes: set[str]) -> list[Permission]:
    if not feature_codes:
        return []
    return list(await session.scalars(select(Permission).where(Permission.feature_code.in_(feature_codes)).order_by(Permission.feature_code, Permission.code)))


async def get_feature_permissions(
    session: AsyncSession,
    feature_code: str,
) -> tuple[Feature, list[Permission]] | None:
    statement = (
        select(Feature, Permission)
        .outerjoin(Permission, Permission.feature_code == Feature.code)
        .where(Feature.code == feature_code)
        .order_by(Permission.code)
    )
    rows = (await session.execute(statement)).all()
    if not rows:
        return None
    return rows[0][0], [row[1] for row in rows if row[1] is not None]


async def get_plan_by_id(session: AsyncSession, plan_id: UUID) -> Plan | None:
    return await session.get(Plan, plan_id)


async def get_plan_by_product_and_code(session: AsyncSession, *, product_code: str, code: str) -> Plan | None:
    return await session.scalar(select(Plan).where(Plan.product_code == product_code, Plan.code == code))


async def get_default_plan_for_product(session: AsyncSession, *, product_code: str, active_only: bool = False) -> Plan | None:
    statement = select(Plan).where(Plan.product_code == product_code, Plan.is_default.is_(True))
    if active_only:
        statement = statement.where(Plan.is_active.is_(True))
    return await session.scalar(statement)


async def get_other_default_plan(session: AsyncSession, *, product_code: str, exclude_plan_id: UUID | None = None) -> Plan | None:
    statement = select(Plan).where(Plan.product_code == product_code, Plan.is_default.is_(True))
    if exclude_plan_id is not None:
        statement = statement.where(Plan.id != exclude_plan_id)
    return await session.scalar(statement.limit(1))


def _plan_conditions(**filters: object) -> list[object]:
    conditions: list[object] = []
    search = filters.get("search")
    if isinstance(search, str) and search:
        pattern = _search_pattern(search)
        conditions.append(or_(Plan.code.ilike(pattern, escape="\\"), Plan.name.ilike(pattern, escape="\\"), Plan.description.ilike(pattern, escape="\\")))
    for field_name in ("product_code", "is_active", "is_default", "is_paid"):
        value = filters.get(field_name)
        if value is not None:
            column = getattr(Plan, field_name)
            conditions.append(column.is_(value) if isinstance(value, bool) else column == value)
    return conditions


async def list_plans(session: AsyncSession, *, page: int, page_size: int, sort_by: str, sort_order: str, **filters: object) -> list[tuple[Plan, Product]]:
    columns = {"sort_order": Plan.sort_order, "price_amount": Plan.price_amount, "created_at": Plan.created_at, "name": Plan.name}
    primary = asc(columns[sort_by]) if sort_order == "asc" else desc(columns[sort_by])
    statement = (
        select(Plan, Product)
        .join(Product, Product.code == Plan.product_code)
        .where(*_plan_conditions(**filters))
        .order_by(primary, Plan.name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def count_plans(session: AsyncSession, **filters: object) -> int:
    return int(await session.scalar(select(func.count(Plan.id)).where(*_plan_conditions(**filters))) or 0)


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
    statement = select(PlanPermission, Permission).join(Permission, Permission.code == PlanPermission.permission_code).where(PlanPermission.plan_id == plan_id).order_by(Permission.code)
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def list_plan_permissions_by_plan_ids(session: AsyncSession, *, plan_ids: set[UUID]) -> list[tuple[PlanPermission, Permission]]:
    if not plan_ids:
        return []
    statement = select(PlanPermission, Permission).join(Permission, Permission.code == PlanPermission.permission_code).where(PlanPermission.plan_id.in_(plan_ids)).order_by(PlanPermission.plan_id, Permission.code)
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def replace_plan_permissions(session: AsyncSession, *, plan_id: UUID, permission_codes: set[str]) -> None:
    await session.execute(delete(PlanPermission).where(PlanPermission.plan_id == plan_id))
    session.add_all([PlanPermission(plan_id=plan_id, permission_code=code) for code in sorted(permission_codes)])
    await session.flush()


async def list_public_products(session: AsyncSession) -> list[tuple[Product, Plan]]:
    statement = select(Product, Plan).join(Plan, Plan.product_code == Product.code).where(Product.is_active.is_(True), Product.is_registration_enabled.is_(True), Plan.is_default.is_(True), Plan.is_active.is_(True)).order_by(Product.sort_order, Product.name)
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def get_public_product_by_code(session: AsyncSession, code: str) -> Product | None:
    return await session.scalar(select(Product).where(Product.code == code, Product.is_active.is_(True), Product.is_registration_enabled.is_(True)))


async def list_active_plans_for_product(session: AsyncSession, *, product_code: str) -> list[Plan]:
    return list(await session.scalars(select(Plan).where(Plan.product_code == product_code, Plan.is_active.is_(True)).order_by(Plan.sort_order, Plan.name)))

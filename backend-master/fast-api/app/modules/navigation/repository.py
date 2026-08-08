from __future__ import annotations

from uuid import UUID

from sqlalchemy import asc, case, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Feature, Product
from app.modules.navigation.models import Menu, MenuGroup


def _search_pattern(search: str) -> str:
    return "%" + search.replace("%", "\\%").replace("_", "\\_") + "%"


def _menu_conditions(*, search: str | None, group_code: str | None, product_code: str | None, parent_id: UUID | None, root_only: bool, is_active: bool | None, is_visible: bool | None) -> list[object]:
    conditions: list[object] = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(or_(Menu.code.ilike(pattern, escape="\\"), Menu.name.ilike(pattern, escape="\\"), Menu.path.ilike(pattern, escape="\\")))
    if product_code is not None:
        conditions.append(Menu.product_code == product_code)
    if group_code is not None:
        conditions.append(Menu.group_code == group_code)
    if parent_id is not None:
        conditions.append(Menu.parent_id == parent_id)
    if root_only:
        conditions.append(Menu.parent_id.is_(None))
    if is_active is not None:
        conditions.append(Menu.is_active.is_(is_active))
    if is_visible is not None:
        conditions.append(Menu.is_visible.is_(is_visible))
    return conditions


async def list_menus(session: AsyncSession, *, page: int, page_size: int, search: str | None, group_code: str | None, product_code: str | None, parent_id: UUID | None, root_only: bool, is_active: bool | None, is_visible: bool | None, sort_by: str, sort_order: str) -> list[tuple[Menu, MenuGroup | None, Product | None, Feature | None]]:
    columns = {"sort_order": Menu.sort_order, "name": Menu.name, "created_at": Menu.created_at}
    primary = asc(columns[sort_by]) if sort_order == "asc" else desc(columns[sort_by])
    statement = (
        select(Menu, MenuGroup, Product, Feature)
        .outerjoin(MenuGroup, MenuGroup.group_code == Menu.group_code)
        .outerjoin(Product, Product.code == Menu.product_code)
        .outerjoin(Feature, Feature.code == Menu.feature_code)
        .where(*_menu_conditions(search=search, group_code=group_code, product_code=product_code, parent_id=parent_id, root_only=root_only, is_active=is_active, is_visible=is_visible))
        .order_by(
            func.coalesce(MenuGroup.group_name, Menu.group_code, ""),
            case((Menu.parent_id.is_(None), 0), else_=1),
            primary,
            Menu.name,
            Menu.code,
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [(row[0], row[1], row[2], row[3]) for row in (await session.execute(statement)).all()]


async def count_menus(session: AsyncSession, *, search: str | None, group_code: str | None, product_code: str | None, parent_id: UUID | None, root_only: bool, is_active: bool | None, is_visible: bool | None) -> int:
    return int(await session.scalar(select(func.count(Menu.id)).where(*_menu_conditions(search=search, group_code=group_code, product_code=product_code, parent_id=parent_id, root_only=root_only, is_active=is_active, is_visible=is_visible))) or 0)


async def get_menu_by_id(session: AsyncSession, menu_id: UUID) -> Menu | None:
    return await session.get(Menu, menu_id)


async def get_menu_by_code(session: AsyncSession, code: str) -> Menu | None:
    return await session.scalar(select(Menu).where(Menu.code == code))


async def get_menu_detail_row(session: AsyncSession, menu_id: UUID) -> tuple[Menu, MenuGroup | None, Product | None, Feature | None] | None:
    statement = (
        select(Menu, MenuGroup, Product, Feature)
        .outerjoin(MenuGroup, MenuGroup.group_code == Menu.group_code)
        .outerjoin(Product, Product.code == Menu.product_code)
        .outerjoin(Feature, Feature.code == Menu.feature_code)
        .where(Menu.id == menu_id)
    )
    row = (await session.execute(statement)).one_or_none()
    return (row[0], row[1], row[2], row[3]) if row else None


async def create_menu(session: AsyncSession, menu: Menu) -> Menu:
    session.add(menu)
    await session.flush()
    return menu


async def update_menu(session: AsyncSession, menu: Menu, values: dict[str, object]) -> Menu:
    for key, value in values.items():
        setattr(menu, key, value)
    await session.flush()
    return menu


async def delete_menu(session: AsyncSession, menu: Menu) -> None:
    await session.delete(menu)
    await session.flush()


async def menu_has_children(session: AsyncSession, *, menu_id: UUID) -> bool:
    return bool(await session.scalar(select(func.count(Menu.id)).where(Menu.parent_id == menu_id)))


async def list_menu_children(session: AsyncSession, *, menu_id: UUID) -> list[Menu]:
    return list(await session.scalars(select(Menu).where(Menu.parent_id == menu_id).order_by(Menu.sort_order, Menu.name)))


async def update_children_group_code(session: AsyncSession, *, menu_id: UUID, group_code: str | None) -> None:
    await session.execute(update(Menu).where(Menu.parent_id == menu_id).values(group_code=group_code))
    await session.flush()


def _menu_group_conditions(search: str | None) -> list[object]:
    if not search:
        return []
    pattern = _search_pattern(search)
    return [or_(MenuGroup.group_code.ilike(pattern, escape="\\"), MenuGroup.group_name.ilike(pattern, escape="\\"))]


async def list_menu_groups(session: AsyncSession, *, page: int, page_size: int, search: str | None) -> list[MenuGroup]:
    statement = select(MenuGroup).where(*_menu_group_conditions(search)).order_by(MenuGroup.group_name, MenuGroup.group_code).offset((page - 1) * page_size).limit(page_size)
    return list(await session.scalars(statement))


async def count_menu_groups(session: AsyncSession, *, search: str | None) -> int:
    return int(await session.scalar(select(func.count(MenuGroup.id)).where(*_menu_group_conditions(search))) or 0)


async def get_menu_group_by_code(session: AsyncSession, group_code: str) -> MenuGroup | None:
    return await session.scalar(select(MenuGroup).where(MenuGroup.group_code == group_code))


async def create_menu_group(session: AsyncSession, menu_group: MenuGroup) -> MenuGroup:
    session.add(menu_group)
    await session.flush()
    return menu_group


async def update_menu_group(session: AsyncSession, menu_group: MenuGroup, values: dict[str, object]) -> MenuGroup:
    for key, value in values.items():
        setattr(menu_group, key, value)
    await session.flush()
    return menu_group


async def menu_group_is_used(session: AsyncSession, group_code: str) -> bool:
    return bool(await session.scalar(select(func.count(Menu.id)).where(Menu.group_code == group_code)))


async def delete_menu_group(session: AsyncSession, menu_group: MenuGroup) -> None:
    await session.delete(menu_group)
    await session.flush()


async def list_admin_menu_tree(session: AsyncSession, *, product_code: str | None, is_active: bool | None) -> list[Menu]:
    conditions: list[object] = []
    if product_code is not None:
        conditions.append(Menu.product_code == product_code)
    if is_active is not None:
        conditions.append(Menu.is_active.is_(is_active))
    return list(await session.scalars(select(Menu).where(*conditions).order_by(Menu.sort_order, Menu.name)))


async def get_candidate_navigation_menus(
    session: AsyncSession,
    *,
    feature_codes: set[str] | None,
) -> list[tuple[Menu, MenuGroup | None]]:
    access_conditions: list[object] = []
    if feature_codes is not None:
        access_conditions.append(
            or_(Menu.parent_id.is_(None), Menu.feature_code.in_(feature_codes))
        )
    statement = (
        select(Menu, MenuGroup)
        .outerjoin(MenuGroup, MenuGroup.group_code == Menu.group_code)
        .outerjoin(Product, Product.code == Menu.product_code)
        .outerjoin(Feature, Feature.code == Menu.feature_code)
        .where(
            Menu.is_active.is_(True),
            Menu.is_visible.is_(True),
            or_(Menu.product_code.is_(None), Product.is_active.is_(True)),
            or_(Menu.feature_code.is_(None), Feature.is_active.is_(True)),
            *access_conditions,
        )
        .order_by(
            func.coalesce(MenuGroup.group_name, ""),
            func.coalesce(MenuGroup.group_code, ""),
            Menu.sort_order,
            Menu.name,
            Menu.code,
        )
    )
    return [(row[0], row[1]) for row in (await session.execute(statement)).all()]


async def list_active_feature_codes(session: AsyncSession) -> set[str]:
    statement = (
        select(Feature.code)
        .join(Product, Product.code == Feature.product_code)
        .where(Feature.is_active.is_(True), Product.is_active.is_(True))
    )
    return set(await session.scalars(statement))

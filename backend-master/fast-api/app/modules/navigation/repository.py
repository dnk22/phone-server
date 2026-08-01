from __future__ import annotations

from uuid import UUID

from sqlalchemy import asc, delete, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Product
from app.modules.navigation.models import Menu, MenuPermission
from app.modules.rbac.models import Permission
from app.shared.enums import MenuPermissionMode


def _search_pattern(search: str) -> str:
    return "%" + search.replace("%", "\\%").replace("_", "\\_") + "%"


def _menu_conditions(
    *,
    search: str | None,
    product_id: UUID | None,
    parent_id: UUID | None,
    is_active: bool | None,
    is_visible: bool | None,
    permission_mode: MenuPermissionMode | None,
) -> list[object]:
    conditions: list[object] = []
    if search:
        pattern = _search_pattern(search)
        conditions.append(
            or_(
                Menu.code.ilike(pattern, escape="\\"),
                Menu.name.ilike(pattern, escape="\\"),
                Menu.path.ilike(pattern, escape="\\"),
                Menu.icon.ilike(pattern, escape="\\"),
            )
        )
    if product_id is not None:
        conditions.append(Menu.product_id == product_id)
    if parent_id is not None:
        conditions.append(Menu.parent_id == parent_id)
    if is_active is not None:
        conditions.append(Menu.is_active.is_(is_active))
    if is_visible is not None:
        conditions.append(Menu.is_visible.is_(is_visible))
    if permission_mode is not None:
        conditions.append(Menu.permission_mode == permission_mode.value)
    return conditions


async def list_menus(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    product_id: UUID | None,
    parent_id: UUID | None,
    is_active: bool | None,
    is_visible: bool | None,
    permission_mode: MenuPermissionMode | None,
    sort_by: str,
    sort_order: str,
) -> list[Menu]:
    columns = {"sort_order": Menu.sort_order, "name": Menu.name, "created_at": Menu.created_at}
    primary = asc(columns[sort_by]) if sort_order == "asc" else desc(columns[sort_by])
    statement = (
        select(Menu)
        .where(
            *_menu_conditions(
                search=search,
                product_id=product_id,
                parent_id=parent_id,
                is_active=is_active,
                is_visible=is_visible,
                permission_mode=permission_mode,
            )
        )
        .order_by(Menu.parent_id.is_not(None), primary, asc(Menu.name))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(await session.scalars(statement))


async def count_menus(
    session: AsyncSession,
    *,
    search: str | None,
    product_id: UUID | None,
    parent_id: UUID | None,
    is_active: bool | None,
    is_visible: bool | None,
    permission_mode: MenuPermissionMode | None,
) -> int:
    statement = select(func.count(Menu.id)).where(
        *_menu_conditions(
            search=search,
            product_id=product_id,
            parent_id=parent_id,
            is_active=is_active,
            is_visible=is_visible,
            permission_mode=permission_mode,
        )
    )
    return int(await session.scalar(statement) or 0)


async def get_menu_by_id(session: AsyncSession, menu_id: UUID) -> Menu | None:
    return await session.get(Menu, menu_id)


async def get_menu_by_code(session: AsyncSession, code: str) -> Menu | None:
    return await session.scalar(select(Menu).where(Menu.code == code))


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


async def list_admin_menu_tree(
    session: AsyncSession,
    *,
    product_id: UUID | None,
    is_active: bool | None,
) -> list[Menu]:
    conditions: list[object] = []
    if product_id is not None:
        conditions.append(Menu.product_id == product_id)
    if is_active is not None:
        conditions.append(Menu.is_active.is_(is_active))
    return list(await session.scalars(select(Menu).where(*conditions).order_by(Menu.parent_id.is_not(None), Menu.sort_order, Menu.name)))


async def count_menu_permissions(session: AsyncSession, *, menu_id: UUID) -> int:
    return int(await session.scalar(select(func.count(MenuPermission.permission_id)).where(MenuPermission.menu_id == menu_id)) or 0)


async def list_menu_permissions(session: AsyncSession, *, menu_id: UUID) -> list[tuple[MenuPermission, Permission]]:
    statement = (
        select(MenuPermission, Permission)
        .join(Permission, Permission.id == MenuPermission.permission_id)
        .where(MenuPermission.menu_id == menu_id)
        .order_by(Permission.code)
    )
    return list((await session.execute(statement)).all())


async def replace_menu_permissions(session: AsyncSession, *, menu_id: UUID, permission_ids: set[UUID]) -> None:
    await session.execute(delete(MenuPermission).where(MenuPermission.menu_id == menu_id))
    for permission_id in permission_ids:
        session.add(MenuPermission(menu_id=menu_id, permission_id=permission_id))
    await session.flush()


async def get_candidate_navigation_menus(session: AsyncSession) -> list[Menu]:
    statement = (
        select(Menu)
        .outerjoin(Product, Product.id == Menu.product_id)
        .where(
            Menu.is_active.is_(True),
            Menu.is_visible.is_(True),
            or_(Menu.product_id.is_(None), Product.is_active.is_(True)),
        )
        .order_by(Menu.parent_id.is_not(None), Menu.sort_order, Menu.name)
    )
    return list(await session.scalars(statement))


async def load_menu_permission_codes(session: AsyncSession, *, menu_ids: set[UUID]) -> dict[UUID, set[str]]:
    if not menu_ids:
        return {}
    statement = (
        select(MenuPermission.menu_id, Permission.code)
        .join(Permission, Permission.id == MenuPermission.permission_id)
        .where(MenuPermission.menu_id.in_(menu_ids), Permission.is_active.is_(True))
    )
    rows = await session.execute(statement)
    grouped: dict[UUID, set[str]] = {menu_id: set() for menu_id in menu_ids}
    for menu_id, permission_code in rows:
        grouped.setdefault(menu_id, set()).add(permission_code)
    return grouped

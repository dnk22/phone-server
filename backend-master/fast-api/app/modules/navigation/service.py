from __future__ import annotations

from datetime import datetime
from math import ceil
from typing import Literal
from uuid import UUID

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException, ConflictException, NotFoundException
from app.database.mixins import utc_now
from app.database.session import commit_or_rollback
from app.modules.catalog import repository as catalog_repository
from app.modules.navigation import repository
from app.modules.navigation.models import Menu
from app.modules.navigation.schemas import (
    MenuCreate,
    MenuDetail,
    MenuListItem,
    MenuPermissionAssignmentRequest,
    MenuPermissionDetail,
    MenuPublic,
    MenuTreeItem,
    MenuUpdate,
    NavigationMenuItem,
    PermissionSummary,
)
from app.modules.rbac import repository as rbac_repository
from app.modules.rbac.service import get_effective_permissions
from app.modules.subscription.service import get_effective_product_ids_for_user
from app.shared.enums import MenuPermissionMode
from app.shared.schemas import PageMeta, PageResponse


def _page_meta(*, page: int, page_size: int, total: int) -> PageMeta:
    return PageMeta(page=page, page_size=page_size, total=total, total_pages=ceil(total / page_size) if total else 0)


def _normalize_code(code: str) -> str:
    return code.strip().lower()


def _normalize_optional(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _not_found() -> NotFoundException:
    return NotFoundException(message="Menu not found.", code=ErrorCode.MENU_NOT_FOUND)


async def _get_menu_or_raise(session: AsyncSession, menu_id: UUID) -> Menu:
    menu = await repository.get_menu_by_id(session, menu_id)
    if menu is None:
        raise _not_found()
    return menu


async def _validate_product(session: AsyncSession, product_id: UUID | None) -> None:
    if product_id is not None and await catalog_repository.get_product_by_id(session, product_id) is None:
        raise AppException(code=ErrorCode.PRODUCT_NOT_FOUND, message="Product not found.", status_code=status.HTTP_404_NOT_FOUND)


async def _validate_parent(
    session: AsyncSession,
    *,
    menu_id: UUID | None,
    parent_id: UUID | None,
    product_id: UUID | None,
) -> None:
    if parent_id is None:
        return
    if menu_id is not None and parent_id == menu_id:
        raise AppException(code=ErrorCode.MENU_SELF_PARENT, message="Menu cannot be its own parent.", status_code=status.HTTP_400_BAD_REQUEST)
    parent = await repository.get_menu_by_id(session, parent_id)
    if parent is None:
        raise NotFoundException(message="Menu parent not found.", code=ErrorCode.MENU_PARENT_NOT_FOUND)
    if parent.parent_id is not None:
        raise AppException(code=ErrorCode.MENU_MAX_DEPTH_EXCEEDED, message="Menus support only two levels.", status_code=status.HTTP_400_BAD_REQUEST)
    if parent.product_id != product_id:
        raise AppException(code=ErrorCode.MENU_PRODUCT_MISMATCH, message="Child menu product must match parent product.", status_code=status.HTTP_400_BAD_REQUEST)


def evaluate_permission_mode(
    *,
    required_permissions: set[str],
    user_permissions: set[str] | frozenset[str],
    mode: MenuPermissionMode | str,
) -> bool:
    if not required_permissions:
        return True
    permission_mode = MenuPermissionMode(mode)
    if permission_mode == MenuPermissionMode.ALL:
        return required_permissions.issubset(user_permissions)
    return bool(required_permissions & set(user_permissions))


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
    sort_by: Literal["sort_order", "name", "created_at"],
    sort_order: Literal["asc", "desc"],
) -> PageResponse[MenuListItem]:
    normalized_search = _normalize_optional(search)
    total = await repository.count_menus(session, search=normalized_search, product_id=product_id, parent_id=parent_id, is_active=is_active, is_visible=is_visible, permission_mode=permission_mode)
    menus = await repository.list_menus(session, page=page, page_size=page_size, search=normalized_search, product_id=product_id, parent_id=parent_id, is_active=is_active, is_visible=is_visible, permission_mode=permission_mode, sort_by=sort_by, sort_order=sort_order)
    return PageResponse(items=[MenuListItem.model_validate(menu) for menu in menus], meta=_page_meta(page=page, page_size=page_size, total=total))


async def create_menu(session: AsyncSession, payload: MenuCreate) -> MenuPublic:
    code = _normalize_code(payload.code)
    async with commit_or_rollback(session):
        if await repository.get_menu_by_code(session, code):
            raise ConflictException(message="Menu code already exists.", code=ErrorCode.MENU_CODE_ALREADY_EXISTS, field="code")
        await _validate_product(session, payload.product_id)
        await _validate_parent(session, menu_id=None, parent_id=payload.parent_id, product_id=payload.product_id)
        menu = await repository.create_menu(
            session,
            Menu(product_id=payload.product_id, parent_id=payload.parent_id, code=code, name=payload.name, path=_normalize_optional(payload.path), icon=_normalize_optional(payload.icon), sort_order=payload.sort_order, permission_mode=payload.permission_mode.value, is_visible=payload.is_visible, is_active=payload.is_active),
        )
    return MenuPublic.model_validate(menu)


async def get_menu_detail(session: AsyncSession, *, menu_id: UUID) -> MenuDetail:
    menu = await _get_menu_or_raise(session, menu_id)
    children = await repository.list_menu_children(session, menu_id=menu.id)
    permission_rows = await repository.list_menu_permissions(session, menu_id=menu.id)
    permissions = [
        PermissionSummary(id=permission.id, code=permission.code, name=permission.name, resource=permission.resource, action=permission.action)
        for _, permission in permission_rows
    ]
    return MenuDetail(
        **MenuPublic.model_validate(menu).model_dump(),
        child_count=len(children),
        permission_count=len(permission_rows),
        permissions=permissions,
    )


async def update_menu(session: AsyncSession, *, menu_id: UUID, payload: MenuUpdate) -> MenuPublic:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(code=ErrorCode.EMPTY_MENU_UPDATE, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
    async with commit_or_rollback(session):
        menu = await _get_menu_or_raise(session, menu_id)
        product_id = changes.get("product_id", menu.product_id)
        parent_id = changes.get("parent_id", menu.parent_id)
        if "product_id" in changes:
            if await repository.menu_has_children(session, menu_id=menu.id):
                raise AppException(code=ErrorCode.MENU_PRODUCT_MISMATCH, message="Cannot change product for a menu that has children.", status_code=status.HTTP_400_BAD_REQUEST)
            await _validate_product(session, product_id)
        if parent_id is not None and await repository.menu_has_children(session, menu_id=menu.id):
            raise AppException(code=ErrorCode.MENU_MAX_DEPTH_EXCEEDED, message="A parent menu with children cannot become a child.", status_code=status.HTTP_400_BAD_REQUEST)
        await _validate_parent(session, menu_id=menu.id, parent_id=parent_id, product_id=product_id)
        if "permission_mode" in changes and changes["permission_mode"] is not None:
            changes["permission_mode"] = changes["permission_mode"].value
        for key in ("path", "icon"):
            if key in changes:
                changes[key] = _normalize_optional(changes[key])
        menu = await repository.update_menu(session, menu, changes)
    return MenuPublic.model_validate(menu)


async def delete_menu(session: AsyncSession, *, menu_id: UUID) -> str:
    async with commit_or_rollback(session):
        menu = await _get_menu_or_raise(session, menu_id)
        if await repository.menu_has_children(session, menu_id=menu.id):
            raise ConflictException(message="Menu has children.", code=ErrorCode.MENU_HAS_CHILDREN)
        await repository.delete_menu(session, menu)
    return "Menu deleted."


def _menu_tree_item(menu: Menu, children: list[MenuTreeItem] | None = None) -> MenuTreeItem:
    return MenuTreeItem(
        id=menu.id,
        product_id=menu.product_id,
        parent_id=menu.parent_id,
        code=menu.code,
        name=menu.name,
        path=menu.path,
        icon=menu.icon,
        sort_order=menu.sort_order,
        permission_mode=MenuPermissionMode(menu.permission_mode),
        is_visible=menu.is_visible,
        is_active=menu.is_active,
        children=children or [],
    )


async def get_admin_menu_tree(session: AsyncSession, *, product_id: UUID | None, is_active: bool | None) -> list[MenuTreeItem]:
    menus = await repository.list_admin_menu_tree(session, product_id=product_id, is_active=is_active)
    roots = [menu for menu in menus if menu.parent_id is None]
    children_by_parent: dict[UUID, list[Menu]] = {}
    for menu in menus:
        if menu.parent_id is not None:
            children_by_parent.setdefault(menu.parent_id, []).append(menu)
    return [_menu_tree_item(root, [_menu_tree_item(child) for child in children_by_parent.get(root.id, [])]) for root in roots]


async def list_menu_permissions(session: AsyncSession, *, menu_id: UUID) -> list[MenuPermissionDetail]:
    await _get_menu_or_raise(session, menu_id)
    rows = await repository.list_menu_permissions(session, menu_id=menu_id)
    return [
        MenuPermissionDetail(menu_id=row.menu_id, permission_id=row.permission_id, permission_code=permission.code, permission_name=permission.name, resource=permission.resource, action=permission.action, created_at=row.created_at)
        for row, permission in rows
    ]


async def replace_menu_permissions(session: AsyncSession, *, menu_id: UUID, payload: MenuPermissionAssignmentRequest) -> list[MenuPermissionDetail]:
    permission_ids = set(payload.permission_ids)
    async with commit_or_rollback(session):
        menu = await _get_menu_or_raise(session, menu_id)
        permissions = await rbac_repository.get_permissions_by_ids(session, permission_ids)
        if permission_ids - {permission.id for permission in permissions}:
            raise AppException(code=ErrorCode.INVALID_MENU_PERMISSION_ASSIGNMENT, message="One or more permissions do not exist.", status_code=status.HTTP_400_BAD_REQUEST)
        for permission in permissions:
            if not permission.is_active:
                raise AppException(code=ErrorCode.INVALID_MENU_PERMISSION_ASSIGNMENT, message="Cannot assign inactive permissions.", status_code=status.HTTP_400_BAD_REQUEST)
            if menu.product_id is None and permission.product_id is not None:
                raise AppException(code=ErrorCode.MENU_PERMISSION_PRODUCT_MISMATCH, message="Global menus can only use system permissions.", status_code=status.HTTP_400_BAD_REQUEST)
            if menu.product_id is not None and permission.product_id not in {None, menu.product_id}:
                raise AppException(code=ErrorCode.MENU_PERMISSION_PRODUCT_MISMATCH, message="Menu permission belongs to another product.", status_code=status.HTTP_400_BAD_REQUEST)
        await repository.replace_menu_permissions(session, menu_id=menu.id, permission_ids=permission_ids)
    return await list_menu_permissions(session, menu_id=menu_id)


def _nav_item(menu: Menu, children: list[NavigationMenuItem] | None = None) -> NavigationMenuItem:
    return NavigationMenuItem(id=menu.id, code=menu.code, name=menu.name, path=menu.path, icon=menu.icon, sort_order=menu.sort_order, children=children or [])


def _menu_passes(
    menu: Menu,
    *,
    required_permissions: set[str],
    user_permissions: frozenset[str],
    effective_product_ids: set[UUID],
) -> bool:
    if required_permissions:
        return evaluate_permission_mode(required_permissions=required_permissions, user_permissions=user_permissions, mode=menu.permission_mode)
    if menu.product_id is None:
        return True
    return menu.product_id in effective_product_ids


def build_navigation_tree(
    *,
    menus: list[Menu],
    permissions_by_menu: dict[UUID, set[str]],
    user_permissions: frozenset[str],
    effective_product_ids: set[UUID],
) -> list[NavigationMenuItem]:
    roots = [menu for menu in menus if menu.parent_id is None]
    menu_ids = {menu.id for menu in menus}
    children_by_parent: dict[UUID, list[Menu]] = {}
    for menu in menus:
        if menu.parent_id is not None and menu.parent_id in menu_ids:
            children_by_parent.setdefault(menu.parent_id, []).append(menu)
    result: list[NavigationMenuItem] = []
    for root in roots:
        visible_children = [
            _nav_item(child)
            for child in children_by_parent.get(root.id, [])
            if _menu_passes(child, required_permissions=permissions_by_menu.get(child.id, set()), user_permissions=user_permissions, effective_product_ids=effective_product_ids)
        ]
        root_passes = _menu_passes(root, required_permissions=permissions_by_menu.get(root.id, set()), user_permissions=user_permissions, effective_product_ids=effective_product_ids)
        if root.path is None and not visible_children:
            continue
        if root_passes or visible_children:
            result.append(_nav_item(root, visible_children))
    return result


async def get_current_user_navigation(session: AsyncSession, *, user_id: UUID, now: datetime | None = None) -> list[NavigationMenuItem]:
    effective_at = now or utc_now()
    permissions = await get_effective_permissions(session, user_id=user_id, now=effective_at)
    effective_product_ids = await get_effective_product_ids_for_user(session, user_id=user_id, now=effective_at)
    menus = await repository.get_candidate_navigation_menus(session)
    permissions_by_menu = await repository.load_menu_permission_codes(session, menu_ids={menu.id for menu in menus})
    return build_navigation_tree(
        menus=menus,
        permissions_by_menu=permissions_by_menu,
        user_permissions=permissions.permission_codes,
        effective_product_ids=effective_product_ids,
    )

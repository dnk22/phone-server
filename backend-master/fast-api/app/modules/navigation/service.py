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
from app.modules.catalog.models import Feature, Product
from app.modules.navigation import repository
from app.modules.navigation.models import Menu, MenuGroup
from app.modules.navigation.schemas import MenuCreate, MenuDetail, MenuGroupCreate, MenuGroupListItem, MenuGroupPublic, MenuGroupUpdate, MenuListItem, MenuPublic, MenuTreeItem, MenuUpdate, NavigationMenuItem
from app.modules.rbac import repository as rbac_repository
from app.modules.rbac.service import get_effective_permissions
from app.modules.subscription.service import get_effective_product_codes_for_user
from app.shared.schemas import PageMeta, PageResponse


def _page_meta(*, page: int, page_size: int, total: int) -> PageMeta:
    return PageMeta(page=page, page_size=page_size, total=total, total_pages=ceil(total / page_size) if total else 0)


def _normalize_code(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip().lower()
    return stripped or None


def _normalize_required_code(value: str) -> str:
    return value.strip().lower()


def _normalize_optional(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _not_found() -> NotFoundException:
    return NotFoundException(message="Menu not found.", code=ErrorCode.MENU_NOT_FOUND)


def _menu_group_not_found() -> NotFoundException:
    return NotFoundException(message="Menu group not found.", code=ErrorCode.MENU_GROUP_NOT_FOUND)


async def _get_menu_or_raise(session: AsyncSession, menu_id: UUID) -> Menu:
    menu = await repository.get_menu_by_id(session, menu_id)
    if menu is None:
        raise _not_found()
    return menu


async def _validate_catalog_links(session: AsyncSession, *, product_code: str | None, feature_code: str | None) -> None:
    if product_code is not None and await catalog_repository.get_product_by_code(session, product_code) is None:
        raise NotFoundException(message="Product not found.", code=ErrorCode.PRODUCT_NOT_FOUND)
    if feature_code is None:
        return
    if product_code is None:
        raise AppException(code=ErrorCode.FEATURE_PRODUCT_MISMATCH, message="A menu feature requires a product.", status_code=status.HTTP_400_BAD_REQUEST)
    feature = await catalog_repository.get_feature_by_code(session, feature_code)
    if feature is None:
        raise NotFoundException(message="Feature not found.", code=ErrorCode.FEATURE_NOT_FOUND)
    if product_code is not None and feature.product_code != product_code:
        raise AppException(code=ErrorCode.FEATURE_PRODUCT_MISMATCH, message="Feature belongs to another product.", status_code=status.HTTP_400_BAD_REQUEST)


async def _validate_group(session: AsyncSession, group_code: str | None) -> None:
    if group_code is not None and await repository.get_menu_group_by_code(session, group_code) is None:
        raise _menu_group_not_found()


async def _validate_parent(session: AsyncSession, *, menu_id: UUID | None, parent_id: UUID | None, group_code: str | None, product_code: str | None) -> Menu | None:
    if parent_id is None:
        return None
    if menu_id is not None and parent_id == menu_id:
        raise AppException(code=ErrorCode.MENU_SELF_PARENT, message="Menu cannot be its own parent.", status_code=status.HTTP_400_BAD_REQUEST)
    parent = await repository.get_menu_by_id(session, parent_id)
    if parent is None:
        raise NotFoundException(message="Menu parent not found.", code=ErrorCode.MENU_PARENT_NOT_FOUND)
    if parent.parent_id is not None:
        raise AppException(code=ErrorCode.MENU_MAX_DEPTH_EXCEEDED, message="Menus support only two levels.", status_code=status.HTTP_400_BAD_REQUEST)
    if parent.group_code != group_code:
        raise AppException(code=ErrorCode.MENU_GROUP_MISMATCH, message="Child menu group must match parent group.", status_code=status.HTTP_400_BAD_REQUEST)
    if parent.product_code is not None and parent.product_code != product_code:
        raise AppException(code=ErrorCode.MENU_PRODUCT_MISMATCH, message="Child menu product must match parent product.", status_code=status.HTTP_400_BAD_REQUEST)
    return parent


def _menu_list_item(menu: Menu, group: MenuGroup | None, product: Product | None, feature: Feature | None) -> MenuListItem:
    return MenuListItem(
        id=menu.id,
        group_code=menu.group_code,
        group_name=group.group_name if group else None,
        product_code=menu.product_code,
        product_name=getattr(product, "name", None),
        feature_code=menu.feature_code,
        feature_name=getattr(feature, "name", None),
        parent_id=menu.parent_id,
        code=menu.code,
        name=menu.name,
        path=menu.path,
        icon=menu.icon,
        sort_order=menu.sort_order,
        is_visible=menu.is_visible,
        is_active=menu.is_active,
    )


async def list_menu_groups(session: AsyncSession, *, page: int, page_size: int, search: str | None) -> PageResponse[MenuGroupListItem]:
    normalized_search = _normalize_optional(search)
    total = await repository.count_menu_groups(session, search=normalized_search)
    groups = await repository.list_menu_groups(session, page=page, page_size=page_size, search=normalized_search)
    return PageResponse(items=[MenuGroupListItem(group_code=item.group_code, group_name=item.group_name) for item in groups], meta=_page_meta(page=page, page_size=page_size, total=total))


async def create_menu_group(session: AsyncSession, payload: MenuGroupCreate) -> MenuGroupPublic:
    async with commit_or_rollback(session):
        if await repository.get_menu_group_by_code(session, payload.group_code):
            raise ConflictException(message="Menu group code already exists.", code=ErrorCode.MENU_GROUP_CODE_ALREADY_EXISTS, field="group_code")
        group = await repository.create_menu_group(session, MenuGroup(group_code=payload.group_code, group_name=payload.group_name))
    return MenuGroupPublic.model_validate(group)


async def get_menu_group_detail(session: AsyncSession, *, group_code: str) -> MenuGroupPublic:
    group = await repository.get_menu_group_by_code(session, _normalize_required_code(group_code))
    if group is None:
        raise _menu_group_not_found()
    return MenuGroupPublic.model_validate(group)


async def update_menu_group(session: AsyncSession, *, group_code: str, payload: MenuGroupUpdate) -> MenuGroupPublic:
    changes = payload.model_dump(exclude_unset=True)
    if not changes or changes.get("group_name") is None:
        raise AppException(code=ErrorCode.EMPTY_MENU_GROUP_UPDATE, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
    async with commit_or_rollback(session):
        group = await repository.get_menu_group_by_code(session, _normalize_required_code(group_code))
        if group is None:
            raise _menu_group_not_found()
        group = await repository.update_menu_group(session, group, changes)
    return MenuGroupPublic.model_validate(group)


async def delete_menu_group(session: AsyncSession, *, group_code: str) -> str:
    code = _normalize_required_code(group_code)
    async with commit_or_rollback(session):
        group = await repository.get_menu_group_by_code(session, code)
        if group is None:
            raise _menu_group_not_found()
        if await repository.menu_group_is_used(session, code):
            raise ConflictException(message="Menu group is in use and cannot be deleted.", code=ErrorCode.MENU_GROUP_IN_USE)
        await repository.delete_menu_group(session, group)
    return "Menu group deleted."


async def list_menus(session: AsyncSession, *, page: int, page_size: int, search: str | None, group_code: str | None, product_code: str | None, parent_id: UUID | None, root_only: bool, is_active: bool | None, is_visible: bool | None, sort_by: Literal["sort_order", "name", "created_at"], sort_order: Literal["asc", "desc"]) -> PageResponse[MenuListItem]:
    normalized_search = _normalize_optional(search)
    normalized_product = _normalize_code(product_code)
    normalized_group = _normalize_code(group_code)
    total = await repository.count_menus(session, search=normalized_search, group_code=normalized_group, product_code=normalized_product, parent_id=parent_id, root_only=root_only, is_active=is_active, is_visible=is_visible)
    rows = await repository.list_menus(session, page=page, page_size=page_size, search=normalized_search, group_code=normalized_group, product_code=normalized_product, parent_id=parent_id, root_only=root_only, is_active=is_active, is_visible=is_visible, sort_by=sort_by, sort_order=sort_order)
    return PageResponse(items=[_menu_list_item(*row) for row in rows], meta=_page_meta(page=page, page_size=page_size, total=total))


async def create_menu(session: AsyncSession, payload: MenuCreate) -> MenuPublic:
    code = _normalize_required_code(payload.code)
    group_code = _normalize_code(payload.group_code)
    product_code = _normalize_code(payload.product_code)
    feature_code = _normalize_code(payload.feature_code)
    async with commit_or_rollback(session):
        if await repository.get_menu_by_code(session, code):
            raise ConflictException(message="Menu code already exists.", code=ErrorCode.MENU_CODE_ALREADY_EXISTS, field="code")
        await _validate_group(session, group_code)
        await _validate_catalog_links(session, product_code=product_code, feature_code=feature_code)
        await _validate_parent(session, menu_id=None, parent_id=payload.parent_id, group_code=group_code, product_code=product_code)
        menu = await repository.create_menu(session, Menu(group_code=group_code, product_code=product_code, feature_code=feature_code, parent_id=payload.parent_id, code=code, name=payload.name, path=_normalize_optional(payload.path), icon=_normalize_optional(payload.icon), sort_order=payload.sort_order, is_visible=payload.is_visible, is_active=payload.is_active))
    return MenuPublic.model_validate(menu)


async def get_menu_detail(session: AsyncSession, *, menu_id: UUID) -> MenuDetail:
    row = await repository.get_menu_detail_row(session, menu_id)
    if row is None:
        raise _not_found()
    menu, group, product, feature = row
    return MenuDetail(
        **MenuPublic.model_validate(menu).model_dump(),
        child_count=len(await repository.list_menu_children(session, menu_id=menu.id)),
        group_name=group.group_name if group else None,
        product_name=getattr(product, "name", None),
        feature_name=getattr(feature, "name", None),
    )


async def update_menu(session: AsyncSession, *, menu_id: UUID, payload: MenuUpdate) -> MenuPublic:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(code=ErrorCode.EMPTY_MENU_UPDATE, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
    if any(changes.get(key, "valid") is None for key in ("name", "sort_order", "is_visible", "is_active")):
        raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Menu name, order, visibility, and active state cannot be null.", status_code=status.HTTP_400_BAD_REQUEST)
    async with commit_or_rollback(session):
        menu = await _get_menu_or_raise(session, menu_id)
        old_group_code = menu.group_code
        for key in ("group_code", "product_code", "feature_code"):
            if key in changes:
                changes[key] = _normalize_code(changes[key])
        group_code = changes.get("group_code", menu.group_code)
        product_code = changes.get("product_code", menu.product_code)
        feature_code = changes.get("feature_code", menu.feature_code)
        parent_id = changes.get("parent_id", menu.parent_id)
        has_children = await repository.menu_has_children(session, menu_id=menu.id)
        if "product_code" in changes and product_code != menu.product_code and has_children:
            raise AppException(code=ErrorCode.MENU_PRODUCT_MISMATCH, message="Cannot change product for a menu that has children.", status_code=status.HTTP_400_BAD_REQUEST)
        if parent_id is not None and has_children:
            raise AppException(code=ErrorCode.MENU_MAX_DEPTH_EXCEEDED, message="A parent menu with children cannot become a child.", status_code=status.HTTP_400_BAD_REQUEST)
        await _validate_group(session, group_code)
        await _validate_catalog_links(session, product_code=product_code, feature_code=feature_code)
        await _validate_parent(session, menu_id=menu.id, parent_id=parent_id, group_code=group_code, product_code=product_code)
        for key in ("path", "icon"):
            if key in changes:
                changes[key] = _normalize_optional(changes[key])
        menu = await repository.update_menu(session, menu, changes)
        if menu.parent_id is None and group_code != old_group_code:
            await repository.update_children_group_code(session, menu_id=menu.id, group_code=group_code)
    return MenuPublic.model_validate(menu)


async def delete_menu(session: AsyncSession, *, menu_id: UUID) -> str:
    async with commit_or_rollback(session):
        menu = await _get_menu_or_raise(session, menu_id)
        if await repository.menu_has_children(session, menu_id=menu.id):
            raise ConflictException(message="Menu has children.", code=ErrorCode.MENU_HAS_CHILDREN)
        await repository.delete_menu(session, menu)
    return "Menu deleted."


def _menu_tree_item(menu: Menu, children: list[MenuTreeItem] | None = None) -> MenuTreeItem:
    return MenuTreeItem(id=menu.id, group_code=menu.group_code, product_code=menu.product_code, feature_code=menu.feature_code, parent_id=menu.parent_id, code=menu.code, name=menu.name, path=menu.path, icon=menu.icon, sort_order=menu.sort_order, is_visible=menu.is_visible, is_active=menu.is_active, children=children or [])


async def get_admin_menu_tree(session: AsyncSession, *, product_code: str | None, is_active: bool | None) -> list[MenuTreeItem]:
    menus = await repository.list_admin_menu_tree(session, product_code=_normalize_code(product_code), is_active=is_active)
    children_by_parent: dict[UUID, list[Menu]] = {}
    for menu in menus:
        if menu.parent_id is not None:
            children_by_parent.setdefault(menu.parent_id, []).append(menu)
    return [_menu_tree_item(root, [_menu_tree_item(child) for child in children_by_parent.get(root.id, [])]) for root in menus if root.parent_id is None]


def _nav_item(menu: Menu, children: list[NavigationMenuItem] | None = None) -> NavigationMenuItem:
    return NavigationMenuItem(id=menu.id, code=menu.code, name=menu.name, path=menu.path, icon=menu.icon, sort_order=menu.sort_order, children=children or [])


def _menu_passes(menu: Menu, *, effective_feature_codes: set[str], effective_product_codes: set[str]) -> bool:
    if menu.feature_code is not None:
        return menu.feature_code in effective_feature_codes
    if menu.product_code is not None:
        return menu.product_code in effective_product_codes
    return True


def build_navigation_tree(*, menus: list[Menu], effective_feature_codes: set[str], effective_product_codes: set[str]) -> list[NavigationMenuItem]:
    menu_ids = {menu.id for menu in menus}
    children_by_parent: dict[UUID, list[Menu]] = {}
    for menu in menus:
        if menu.parent_id is not None and menu.parent_id in menu_ids:
            children_by_parent.setdefault(menu.parent_id, []).append(menu)
    result: list[NavigationMenuItem] = []
    for root in (menu for menu in menus if menu.parent_id is None):
        visible_children = [_nav_item(child) for child in children_by_parent.get(root.id, []) if _menu_passes(child, effective_feature_codes=effective_feature_codes, effective_product_codes=effective_product_codes)]
        if root.path is None and not visible_children:
            continue
        if _menu_passes(root, effective_feature_codes=effective_feature_codes, effective_product_codes=effective_product_codes) or visible_children:
            result.append(_nav_item(root, visible_children))
    return result


async def get_current_user_navigation(session: AsyncSession, *, user_id: UUID, is_system_admin: bool = False, now: datetime | None = None) -> list[NavigationMenuItem]:
    menus = await repository.get_candidate_navigation_menus(session)
    if is_system_admin:
        return build_navigation_tree(menus=menus, effective_feature_codes={menu.feature_code for menu in menus if menu.feature_code}, effective_product_codes={menu.product_code for menu in menus if menu.product_code})
    effective_at = now or utc_now()
    permissions = await get_effective_permissions(session, user_id=user_id, now=effective_at)
    features = await rbac_repository.get_feature_codes_for_permission_codes(session, set(permissions.permission_codes))
    products = await get_effective_product_codes_for_user(session, user_id=user_id, now=effective_at)
    return build_navigation_tree(menus=menus, effective_feature_codes=features, effective_product_codes=products)

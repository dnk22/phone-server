from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext
from app.modules.navigation import service
from app.modules.navigation.schemas import (
    MenuCreate,
    MenuDetail,
    MenuListItem,
    MenuPermissionAssignmentRequest,
    MenuPermissionDetail,
    MenuPublic,
    MenuTreeItem,
    MenuUpdate,
)
from app.modules.rbac.constants import CorePermissionCodes
from app.modules.rbac.dependencies import require_permission
from app.shared.enums import MenuPermissionMode
from app.shared.schemas import ErrorResponse, MessageResponse, PageResponse

router = APIRouter(prefix="/admin/menus", tags=["Admin Menus"])


@router.get("", response_model=PageResponse[MenuListItem], operation_id="listMenus")
async def list_menus(
    auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.MENU_READ))],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: str | None = None,
    product_id: UUID | None = None,
    parent_id: UUID | None = None,
    is_active: bool | None = None,
    is_visible: bool | None = None,
    permission_mode: MenuPermissionMode | None = None,
    sort_by: Literal["sort_order", "name", "created_at"] = "sort_order",
    sort_order: Literal["asc", "desc"] = "asc",
) -> PageResponse[MenuListItem]:
    return await service.list_menus(db, page=page, page_size=page_size, search=search, product_id=product_id, parent_id=parent_id, is_active=is_active, is_visible=is_visible, permission_mode=permission_mode, sort_by=sort_by, sort_order=sort_order)


@router.post("", response_model=MenuPublic, status_code=status.HTTP_201_CREATED, operation_id="createMenu", responses={409: {"model": ErrorResponse}})
async def create_menu(payload: MenuCreate, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.MENU_CREATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> MenuPublic:
    return await service.create_menu(db, payload)


@router.get("/tree", response_model=list[MenuTreeItem], operation_id="getAdminMenuTree")
async def get_admin_menu_tree(auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.MENU_READ))], db: Annotated[AsyncSession, Depends(get_db_session)], product_id: UUID | None = None, is_active: bool | None = None) -> list[MenuTreeItem]:
    return await service.get_admin_menu_tree(db, product_id=product_id, is_active=is_active)


@router.get("/{menu_id}", response_model=MenuDetail, operation_id="getMenu")
async def get_menu(menu_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.MENU_READ))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> MenuDetail:
    return await service.get_menu_detail(db, menu_id=menu_id)


@router.patch("/{menu_id}", response_model=MenuPublic, operation_id="updateMenu")
async def update_menu(menu_id: UUID, payload: MenuUpdate, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.MENU_UPDATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> MenuPublic:
    return await service.update_menu(db, menu_id=menu_id, payload=payload)


@router.delete("/{menu_id}", response_model=MessageResponse, operation_id="deleteMenu", responses={409: {"model": ErrorResponse}})
async def delete_menu(menu_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.MENU_DELETE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> MessageResponse:
    return MessageResponse(message=await service.delete_menu(db, menu_id=menu_id))


@router.get("/{menu_id}/permissions", response_model=list[MenuPermissionDetail], operation_id="listMenuPermissions")
async def list_menu_permissions(menu_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.MENU_READ))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> list[MenuPermissionDetail]:
    return await service.list_menu_permissions(db, menu_id=menu_id)


@router.put("/{menu_id}/permissions", response_model=list[MenuPermissionDetail], operation_id="replaceMenuPermissions")
async def replace_menu_permissions(menu_id: UUID, payload: MenuPermissionAssignmentRequest, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.MENU_ASSIGN_PERMISSION))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> list[MenuPermissionDetail]:
    return await service.replace_menu_permissions(db, menu_id=menu_id, payload=payload)

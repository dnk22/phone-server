from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext
from app.modules.navigation import service
from app.modules.navigation.schemas import MenuCreate, MenuDetail, MenuListItem, MenuPublic, MenuTreeItem, MenuUpdate
from app.core.authorization import require_system_admin
from app.shared.schemas import ErrorResponse, MessageResponse, PageResponse

router = APIRouter(prefix="/admin/menus", tags=["Admin Menus"])


@router.get("", response_model=PageResponse[MenuListItem], operation_id="listMenus")
async def list_menus(
    auth: Annotated[AuthContext, Depends(require_system_admin())],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: str | None = None,
    product_code: str | None = None,
    parent_id: UUID | None = None,
    is_active: bool | None = None,
    is_visible: bool | None = None,
    sort_by: Literal["sort_order", "name", "created_at"] = "sort_order",
    sort_order: Literal["asc", "desc"] = "asc",
) -> PageResponse[MenuListItem]:
    return await service.list_menus(db, page=page, page_size=page_size, search=search, product_code=product_code, parent_id=parent_id, is_active=is_active, is_visible=is_visible, sort_by=sort_by, sort_order=sort_order)


@router.post("", response_model=MenuPublic, status_code=status.HTTP_201_CREATED, operation_id="createMenu", responses={409: {"model": ErrorResponse}})
async def create_menu(payload: MenuCreate, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> MenuPublic:
    return await service.create_menu(db, payload)


@router.get("/tree", response_model=list[MenuTreeItem], operation_id="getAdminMenuTree")
async def get_admin_menu_tree(auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)], product_code: str | None = None, is_active: bool | None = None) -> list[MenuTreeItem]:
    return await service.get_admin_menu_tree(db, product_code=product_code, is_active=is_active)


@router.get("/{menu_id}", response_model=MenuDetail, operation_id="getMenu")
async def get_menu(menu_id: UUID, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> MenuDetail:
    return await service.get_menu_detail(db, menu_id=menu_id)


@router.patch("/{menu_id}", response_model=MenuPublic, operation_id="updateMenu")
async def update_menu(menu_id: UUID, payload: MenuUpdate, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> MenuPublic:
    return await service.update_menu(db, menu_id=menu_id, payload=payload)


@router.delete("/{menu_id}", response_model=MessageResponse, operation_id="deleteMenu", responses={409: {"model": ErrorResponse}})
async def delete_menu(menu_id: UUID, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> MessageResponse:
    return MessageResponse(message=await service.delete_menu(db, menu_id=menu_id))
